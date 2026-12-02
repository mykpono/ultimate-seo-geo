#!/usr/bin/env python3
"""
Check security headers relevant to SEO trust signals.

Validates HTTPS, HSTS, CSP, X-Frame-Options, X-Content-Type-Options,
Referrer-Policy, and Permissions-Policy.

Also reads the site's TLS certificate (the "certificate" block): whether browsers
accept it, when it expires and who issued it. Certificate findings are shown,
not scored: "score" is the HTTPS and header score it always was.

Usage:
    python security_headers.py https://example.com
    python security_headers.py https://example.com --json
"""

import argparse
import json
import socket
import ssl
import sys
from datetime import datetime, timezone
from urllib.parse import urlparse

try:
    import requests
except ImportError:
    print("Error: requests library required. Install with: pip install requests")
    sys.exit(1)

try:
    import certifi
except ImportError:  # requests ships with certifi; without it the system store is used
    certifi = None

from url_safety import validate_url

# A certificate this close to expiry, with under a third of its lifetime left, has
# missed its renewal. Automated issuers renew at about a third remaining, so the
# second test keeps short-lived certificates (six days, 45 days) from always tripping.
CERT_EXPIRY_WARN_DAYS = 14
CERT_RENEWAL_FRACTION = 1 / 3
CERT_LEARN_MORE = "https://web.dev/articles/why-https-matters"


SECURITY_HEADERS = {
    "strict-transport-security": {
        "label": "HSTS (Strict-Transport-Security)",
        "weight": 20,
        "description": "Forces browsers to use HTTPS. Prevents downgrade attacks.",
        "recommendation": 'Add header: Strict-Transport-Security: max-age=31536000; includeSubDomains',
    },
    "content-security-policy": {
        "label": "Content-Security-Policy (CSP)",
        "weight": 15,
        "description": "Prevents XSS, clickjacking, and code injection.",
        "recommendation": "Add a Content-Security-Policy header restricting script/style sources.",
    },
    "x-frame-options": {
        "label": "X-Frame-Options",
        "weight": 10,
        "description": "Prevents clickjacking by controlling iframe embedding.",
        "recommendation": "Add header: X-Frame-Options: SAMEORIGIN",
    },
    "x-content-type-options": {
        "label": "X-Content-Type-Options",
        "weight": 10,
        "description": "Prevents MIME-type sniffing.",
        "recommendation": "Add header: X-Content-Type-Options: nosniff",
    },
    "referrer-policy": {
        "label": "Referrer-Policy",
        "weight": 10,
        "description": "Controls how much referrer info is shared.",
        "recommendation": "Add header: Referrer-Policy: strict-origin-when-cross-origin",
    },
    "permissions-policy": {
        "label": "Permissions-Policy",
        "weight": 10,
        "description": "Controls browser feature access (camera, microphone, geolocation).",
        "recommendation": "Add header: Permissions-Policy: camera=(), microphone=(), geolocation=()",
    },
}


def _issue(code: str, severity: str, finding: str, fix: str, evidence: str = "") -> dict:
    """One finding in the shape generate_report.py renders: what is wrong, what shows it, what to do.

    Each code is the one generate_report.py derived from this script's old one-line
    wording, so a --previous run from before the change still matches its findings.
    """
    issue = {"code": code, "severity": severity, "finding": finding, "fix": fix, "confidence": "Confirmed"}
    if evidence:
        issue["evidence"] = evidence
    return issue


def _cert_time(text):
    """A certificate's notBefore / notAfter ("Feb 13 12:00:00 2027 GMT") as aware UTC, else None."""
    try:
        return datetime.fromtimestamp(ssl.cert_time_to_seconds(text), tz=timezone.utc)
    except (TypeError, ValueError):
        return None


def _name(parts) -> str:
    """organizationName (else commonName) from a certificate's issuer or subject tuple."""
    flat = {k: v for rdn in parts or () for k, v in rdn}
    return flat.get("organizationName") or flat.get("commonName") or ""


def _fetch_certificate(host: str, port: int, timeout: int) -> dict:
    """The verified peer certificate, as ssl.getpeercert() returns it. Raises on any failure."""
    context = ssl.create_default_context(cafile=certifi.where() if certifi else None)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            return tls.getpeercert()


def check_certificate(host: str, port: int = 443, timeout: int = 10, now=None, fetch=_fetch_certificate) -> dict:
    """{measured, valid, expires, days_left, issuer, error, issues} for one host's TLS certificate.

    valid is True when the handshake verifies against the public roots and the
    host name; False when verification fails (expired, wrong host, self-signed,
    incomplete chain); None when the host could not be reached on the port, which
    says nothing about the certificate.
    """
    out = {"host": host, "measured": False, "valid": None, "expires": None, "not_before": None,
           "days_left": None, "issuer": "", "error": None, "issues": []}
    safety = validate_url(f"https://{host}:{port}/")
    if not safety.ok:
        out["error"] = f"URL safety check failed: {safety.reason}"
        return out
    try:
        cert = fetch(host, port, timeout)
    except ssl.SSLCertVerificationError as e:
        reason = getattr(e, "verify_message", "") or str(e)
        out.update(measured=True, valid=False, error=reason)
        out["issues"].append({
            "code": "certificate-invalid", "severity": "critical",
            "finding": f"Browsers reject the TLS certificate for {host}",
            "evidence": f"TLS handshake with {host}:{port} failed verification: {reason}",
            "impact": "Browsers show a full-page security warning instead of the site, and crawlers stop fetching it.",
            "fix": "Renew or reissue the certificate so it is unexpired, covers this host name and includes "
                   "the full chain, and turn on automatic renewal.",
            "confidence": "Confirmed",
            "falsifiability": f"Wrong if https://{host}/ opens in a browser with no certificate warning.",
            "learn_more": CERT_LEARN_MORE,
        })
        return out
    except (ssl.SSLError, OSError) as e:
        out["error"] = f"Could not read the certificate: {e}"[:200]
        return out

    now = now or datetime.now(timezone.utc)
    expires, starts = _cert_time(cert.get("notAfter")), _cert_time(cert.get("notBefore"))
    out.update(measured=True, valid=True, issuer=_name(cert.get("issuer")))
    if not expires:
        return out
    out["expires"] = expires.strftime("%Y-%m-%d")
    out["not_before"] = starts.strftime("%Y-%m-%d") if starts else None
    left = (expires - now).total_seconds() / 86400
    out["days_left"] = int(left)
    lifetime = (expires - starts).total_seconds() / 86400 if starts else 0
    overdue = not lifetime or left / lifetime < CERT_RENEWAL_FRACTION
    if left <= CERT_EXPIRY_WARN_DAYS and overdue:
        days = max(out["days_left"], 0)
        out["issues"].append({
            "code": "certificate-expiring", "severity": "medium",
            "finding": f"The TLS certificate for {host} expires in {days} day{'' if days == 1 else 's'}",
            "evidence": f"Certificate for {host} issued by {out['issuer'] or 'an unnamed issuer'}, "
                        f"valid until {out['expires']}.",
            "impact": "Once it expires, browsers show a full-page security warning instead of the site.",
            "fix": "Renew the certificate now and check why automatic renewal did not run.",
            "confidence": "Confirmed",
            "falsifiability": "Wrong if the certificate is renewed before that date.",
            "learn_more": CERT_LEARN_MORE,
        })
    return out


def check_security_headers(url: str, timeout: int = 15, certificate: bool = True) -> dict:
    """
    Check security headers for a URL.

    Args:
        url: URL to check
        timeout: Request timeout in seconds

    Returns:
        Dictionary with security header analysis
    """
    parsed = urlparse(url)
    if not parsed.scheme:
        url = f"https://{url}"
        parsed = urlparse(url)

    result = {
        "url": url,
        "score": 0,
        "https": False,
        "headers_present": {},
        "headers_missing": {},
        "header_values": {},
        "issues": [],
        "recommendations": [],
        "error": None,
    }

    # Read before the page request: an invalid certificate makes that request fail. The
    # check then still ends in "error" (unmeasured, as before), with the certificate
    # finding saying why.
    if certificate and parsed.scheme == "https" and parsed.hostname:
        result["certificate"] = check_certificate(parsed.hostname, parsed.port or 443, min(timeout, 10))
        result["issues"].extend(result["certificate"].pop("issues"))

    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": "Mozilla/5.0 (compatible; UltimateSEO/1.8)"
        }, allow_redirects=True)

        # Check HTTPS
        if resp.url.startswith("https://"):
            result["https"] = True
            result["score"] += 25
        else:
            result["issues"].append(_issue(
                "site-not-using-https", "critical", "Site is not served over HTTPS",
                "Serve every page over HTTPS and 301-redirect each HTTP URL to its HTTPS equivalent.",
                f"Final URL after redirects: {resp.url}"))
            result["recommendations"].append("Migrate to HTTPS and set up 301 redirects from HTTP")

        # Check each security header
        response_headers = {k.lower(): v for k, v in resp.headers.items()}

        for header_key, header_info in SECURITY_HEADERS.items():
            if header_key in response_headers:
                value = response_headers[header_key]
                result["headers_present"][header_info["label"]] = value
                result["header_values"][header_key] = value
                result["score"] += header_info["weight"]

                # Validate HSTS specifics
                if header_key == "strict-transport-security":
                    if "max-age=" in value.lower():
                        try:
                            max_age = int(value.lower().split("max-age=")[1].split(";")[0].strip())
                            if max_age < 31536000:
                                result["issues"].append(_issue(
                                    "hsts-max-age-is-s", "medium", f"HSTS max-age is {max_age}s, under one year",
                                    "Raise it: Strict-Transport-Security: max-age=31536000; includeSubDomains",
                                    f"Strict-Transport-Security: {value}"))
                        except (ValueError, IndexError):
                            result["issues"].append(_issue(
                                "hsts-max-age-invalid", "medium", "HSTS max-age is not a number, so browsers ignore the header",
                                "Set Strict-Transport-Security: max-age=31536000; includeSubDomains",
                                f"Strict-Transport-Security: {value}"))
                    if "includesubdomains" not in value.lower():
                        result["issues"].append(_issue(
                            "hsts-missing-includesubdomains-directive", "medium", "HSTS header has no includeSubDomains directive",
                            "Add includeSubDomains once every subdomain serves HTTPS: "
                            "Strict-Transport-Security: max-age=31536000; includeSubDomains",
                            f"Strict-Transport-Security: {value}"))
            else:
                result["headers_missing"][header_info["label"]] = header_info["description"]
                result["recommendations"].append(
                    f"{header_info['label']}: {header_info['recommendation']}"
                )

        # Cap score at 100
        result["score"] = min(result["score"], 100)

        # Summary issues
        # Missing hardening headers on an HTTPS site is the middle tier of every rubric
        # in references/ (technical-checklist.md, cite-domain-rating.md T02): the failing
        # tier is no HTTPS, which is reported above as critical.
        missing = [(info["label"], info["recommendation"]) for key, info in SECURITY_HEADERS.items()
                   if info["label"] in result["headers_missing"]]
        if missing:
            result["issues"].append(_issue(
                "security-headers-missing", "medium",
                f"{len(missing)} security header(s) missing: {', '.join(label for label, _ in missing)}",
                " ".join(rec if rec.endswith(".") else rec + "." for _, rec in missing),
                "Absent from the response headers of " + resp.url))

    except requests.exceptions.RequestException as e:
        result["error"] = str(e)

    return result


def main():
    parser = argparse.ArgumentParser(description="Check security headers for SEO")
    parser.add_argument("url", help="URL to check")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    parser.add_argument("--no-certificate", action="store_true", help="Skip the TLS certificate check")

    args = parser.parse_args()
    result = check_security_headers(args.url, certificate=not args.no_certificate)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    if result["error"]:
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"Security Headers — {result['url']}")
    print("=" * 50)

    # HTTPS status
    https_icon = "✅" if result["https"] else "🔴"
    print(f"{https_icon} HTTPS: {'Yes' if result['https'] else 'No'}")
    print(f"Security Score: {result['score']}/100")
    cert = result.get("certificate") or {}
    if cert.get("valid"):
        print(f"✅ Certificate: valid until {cert.get('expires')} ({cert.get('days_left')} days), "
              f"issued by {cert.get('issuer') or 'unknown'}")
    elif cert.get("valid") is False:
        print(f"🔴 Certificate: rejected ({cert.get('error')})")
    elif cert:
        print(f"ℹ️ Certificate: not read ({cert.get('error')})")

    if result["headers_present"]:
        print(f"\n✅ Present ({len(result['headers_present'])}):")
        for header, value in result["headers_present"].items():
            print(f"  {header}: {value[:80]}")

    if result["headers_missing"]:
        print(f"\n❌ Missing ({len(result['headers_missing'])}):")
        for header, desc in result["headers_missing"].items():
            print(f"  {header}")
            print(f"    → {desc}")

    if result["issues"]:
        print(f"\nIssues:")
        for issue in result["issues"]:
            print(f"  [{issue['severity']}] {issue['finding']}")
            print(f"    Fix: {issue['fix']}")

    if result["recommendations"]:
        print(f"\nRecommendations:")
        for rec in result["recommendations"][:5]:
            print(f"  💡 {rec}")


if __name__ == "__main__":
    main()
