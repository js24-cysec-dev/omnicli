#!/usr/bin/env python3
"""Generate catalog.psv and bundles.psv for omnicli.

Edit this file, then run:

    python3 tools/build_catalog.py
    python3 tools/build_catalog.py --check-apt /path/to/index.json

The optional index.json is the package-name dump used during development
(Ubuntu noble + Kali rolling) and is not required to build the catalog.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROWS: list[list[str]] = []


def alt(*items: str) -> str:
    return ";".join(i for i in items if i)


def apt(pkg: str) -> str:
    return "apt:" + pkg


def snap(pkg: str, classic: bool = False) -> str:
    return "snap:" + pkg + (":classic" if classic else "")


def pipx(pkg: str) -> str:
    return "pipx:" + pkg


def go(module: str, version: str = "latest") -> str:
    if "@" in module:
        return "go:" + module
    return "go:" + module + "@" + version


def npm(pkg: str) -> str:
    return "npm:" + pkg


def cargo(pkg: str) -> str:
    return "cargo:" + pkg


def gem(pkg: str) -> str:
    return "gem:" + pkg


def winget(pkg: str) -> str:
    return "winget:" + pkg


def choco(pkg: str) -> str:
    return "choco:" + pkg


def scoop(pkg: str) -> str:
    return "scoop:" + pkg


def manual(url: str) -> str:
    return "manual:" + url


def T(
    tool_id: str,
    name: str,
    category: str,
    summary: str,
    command: str,
    ubuntu: str,
    kali: str,
    windows: str,
    url: str = "",
    note: str = "",
    tags: str = "",
) -> None:
    for field in (tool_id, name, category, summary, command, ubuntu, kali, windows, url, note, tags):
        if "|" in field:
            raise SystemExit(f"pipe in {tool_id}: {field!r}")
    ROWS.append([tool_id, name, category, summary, command, ubuntu, kali, windows, url, note, tags])


# ── recon ────────────────────────────────────────────────────────────────────
T("nmap", "Nmap", "recon", "Network mapping, port scanning and NSE scripting", "nmap",
  apt("nmap"), apt("nmap"), alt(winget("Insecure.Nmap"), choco("nmap")),
  "https://nmap.org", "SYN scans need root; use sudo or an elevated shell.", "ports,scan,discovery")

T("masscan", "Masscan", "recon", "Asynchronous Internet-scale port scanner", "masscan",
  apt("masscan"), apt("masscan"), manual("https://github.com/robertdavidgraham/masscan"),
  "https://github.com/robertdavidgraham/masscan", "Needs root and a tuned --rate; easily trips IDS.", "ports,scan")

T("amass", "Amass", "recon", "Attack-surface mapping and subdomain enumeration", "amass",
  go("github.com/owasp-amass/amass/v4/cmd/amass"), apt("amass"),
  winget("OWASP.Amass"),
  "https://owasp.org/www-project-amass/", "Many modules need API keys.", "subdomains,osint")

T("subfinder", "Subfinder", "recon", "Passive subdomain discovery from public sources", "subfinder",
  go("github.com/projectdiscovery/subfinder/v2/cmd/subfinder"), apt("subfinder"),
  go("github.com/projectdiscovery/subfinder/v2/cmd/subfinder"),
  "https://github.com/projectdiscovery/subfinder", "API keys improve coverage.", "subdomains,osint")

T("nuclei", "Nuclei", "recon", "Template-driven vulnerability and exposure scanner", "nuclei",
  go("github.com/projectdiscovery/nuclei/v3/cmd/nuclei"), apt("nuclei"),
  go("github.com/projectdiscovery/nuclei/v3/cmd/nuclei"),
  "https://github.com/projectdiscovery/nuclei", "Update templates separately: nuclei -update-templates.", "vuln-scan,templates")

T("httpx", "httpx", "recon", "Fast HTTP probing, fingerprinting and tech detection", "httpx",
  go("github.com/projectdiscovery/httpx/cmd/httpx"), apt("httpx-toolkit"),
  go("github.com/projectdiscovery/httpx/cmd/httpx"),
  "https://github.com/projectdiscovery/httpx", "Kali names the package httpx-toolkit to avoid a Python clash.", "http,probe")

T("dnsx", "dnsx", "recon", "Bulk DNS resolution and wildcard detection", "dnsx",
  go("github.com/projectdiscovery/dnsx/cmd/dnsx"), apt("dnsx"),
  go("github.com/projectdiscovery/dnsx/cmd/dnsx"),
  "https://github.com/projectdiscovery/dnsx", "Works well with subfinder output.", "dns,recon")

T("naabu", "Naabu", "recon", "Fast SYN/CONNECT port scanner from ProjectDiscovery", "naabu",
  go("github.com/projectdiscovery/naabu/v2/cmd/naabu"), apt("naabu"),
  go("github.com/projectdiscovery/naabu/v2/cmd/naabu"),
  "https://github.com/projectdiscovery/naabu", "SYN mode needs root; CONNECT mode does not.", "ports,scan")

T("katana", "Katana", "recon", "Next-generation crawling and spidering framework", "katana",
  go("github.com/projectdiscovery/katana/cmd/katana"), apt("katana"),
  go("github.com/projectdiscovery/katana/cmd/katana"),
  "https://github.com/projectdiscovery/katana", "Headless mode needs a Chrome install.", "crawl,web")

T("ffuf", "ffuf", "recon", "Fast web fuzzer for content and parameter discovery", "ffuf",
  apt("ffuf"), apt("ffuf"), winget("ffuf.ffuf"),
  "https://github.com/ffuf/ffuf", "Wordlists are separate.", "fuzz,web")

T("gobuster", "Gobuster", "recon", "Directory, DNS, vhost and cloud bucket busting", "gobuster",
  apt("gobuster"), apt("gobuster"), go("github.com/OJ/gobuster/v3"),
  "https://github.com/OJ/gobuster", "Needs a wordlist; start small.", "fuzz,web")

T("feroxbuster", "Feroxbuster", "recon", "Recursive content discovery written in Rust", "feroxbuster",
  cargo("feroxbuster"), apt("feroxbuster"),
  choco("feroxbuster"),
  "https://github.com/epi052/feroxbuster", "Fast recursive scans; watch the request rate.", "fuzz,web")

T("dirsearch", "dirsearch", "recon", "Web path brute-forcer with a built-in wordlist", "dirsearch",
  apt("dirsearch"), apt("dirsearch"), pipx("dirsearch"),
  "https://github.com/maurosoria/dirsearch", "Tune threads and delays on production sites.", "fuzz,web")

T("wafw00f", "wafw00f", "recon", "Fingerprints web application firewalls", "wafw00f",
  apt("wafw00f"), apt("wafw00f"), pipx("wafw00f"),
  "https://github.com/EnableSecurity/wafw00f", "Useful before tuning WAF evasion tests.", "waf,web")

T("nikto", "Nikto", "recon", "Classic web server misconfiguration scanner", "nikto",
  apt("nikto"), apt("nikto"), "-",
  "https://github.com/sullo/nikto", "Perl-based; run in WSL or on Linux. Noisy; expect IDS and WAF alerts.", "web,scan")

T("sqlmap", "sqlmap", "recon", "Automated SQL injection detection and exploitation", "sqlmap",
  apt("sqlmap"), apt("sqlmap"), choco("sqlmap"),
  "https://sqlmap.org", "Authorized applications only.", "sqli,web")

T("whatweb", "WhatWeb", "recon", "Web technology and fingerprint scanner", "whatweb",
  apt("whatweb"), apt("whatweb"), "-",
  "https://github.com/urbanadventurer/WhatWeb", "Ruby-based; run in WSL on Windows. Useful for a first-pass web fingerprint.", "web,fingerprint")

T("dnsrecon", "DNSRecon", "recon", "DNS enumeration and zone transfer checks", "dnsrecon",
  apt("dnsrecon"), apt("dnsrecon"), pipx("dnsrecon"),
  "https://github.com/darkoperator/dnsrecon", "Try AXFR only on domains you are authorized to test.", "dns,recon")

T("dnsenum", "DNSEnum", "recon", "DNS information gathering and subdomain brute force", "dnsenum",
  apt("dnsenum"), apt("dnsenum"), manual("https://github.com/fwaeytens/dnsenum"),
  "https://github.com/fwaeytens/dnsenum", "Older codebase; works best on Linux or WSL.", "dns,recon")

T("fierce", "Fierce", "recon", "Domain DNS scanner and non-contiguous IP discovery", "fierce",
  apt("fierce"), apt("fierce"), manual("https://github.com/mschwager/fierce"),
  "https://github.com/mschwager/fierce", "Python 3 rewrite; run from WSL on Windows.", "dns,recon")

T("theharvester", "theHarvester", "recon", "Emails, hosts and subdomains from public sources", "theHarvester",
  pipx("theHarvester"), apt("theharvester"), pipx("theHarvester"),
  "https://github.com/laramies/theHarvester", "Many sources need API keys.", "osint,email")

T("recon-ng", "recon-ng", "recon", "Modular web reconnaissance framework", "recon-ng",
  manual("https://github.com/lanmaster53/recon-ng"), apt("recon-ng"), manual("https://github.com/lanmaster53/recon-ng"),
  "https://github.com/lanmaster53/recon-ng", "Enter the marketplace and install modules after first launch.", "osint,framework")

T("spiderfoot", "SpiderFoot", "recon", "OSINT automation and correlation engine", "spiderfoot",
  manual("https://github.com/smicallef/spiderfoot"), apt("spiderfoot"), manual("https://github.com/smicallef/spiderfoot"),
  "https://www.spiderfoot.net", "Web UI binds to localhost by default; scope targets carefully.", "osint,automation")

T("shodan", "Shodan CLI", "recon", "Query the Shodan Internet-device index", "shodan",
  pipx("shodan"), pipx("shodan"), pipx("shodan"),
  "https://cli.shodan.io", "Needs a Shodan API key.", "osint,api")

T("censys", "Censys CLI", "recon", "Query Censys hosts, certificates and services", "censys",
  pipx("censys"), pipx("censys"), pipx("censys"),
  "https://github.com/censys/censys-python", "Needs Censys API credentials.", "osint,api")

T("gau", "gau", "recon", "Fetch known URLs from AlienVault, Wayback and Common Crawl", "gau",
  go("github.com/lc/gau/v2/cmd/gau"), go("github.com/lc/gau/v2/cmd/gau"), go("github.com/lc/gau/v2/cmd/gau"),
  "https://github.com/lc/gau", "Respect rate limits on public archives.", "urls,osint")

T("waybackurls", "waybackurls", "recon", "Pull known URLs from the Wayback Machine", "waybackurls",
  go("github.com/tomnomnom/waybackurls"), go("github.com/tomnomnom/waybackurls"), go("github.com/tomnomnom/waybackurls"),
  "https://github.com/tomnomnom/waybackurls", "Small and fast; pipe into httpx.", "urls,osint")

T("assetfinder", "Assetfinder", "recon", "Find domains and subdomains related to a target", "assetfinder",
  go("github.com/tomnomnom/assetfinder"), apt("assetfinder"), go("github.com/tomnomnom/assetfinder"),
  "https://github.com/tomnomnom/assetfinder", "Passive only; verify results.", "subdomains,osint")

T("findomain", "Findomain", "recon", "Cross-platform subdomain enumerator", "findomain",
  cargo("findomain"), apt("findomain"), manual("https://github.com/Findomain/Findomain/releases"),
  "https://github.com/Findomain/Findomain", "Supports API-backed sources.", "subdomains,osint")

T("rustscan", "RustScan", "recon", "Modern port scanner that hands results to Nmap", "rustscan",
  cargo("rustscan"), apt("rustscan"), cargo("rustscan"),
  "https://github.com/bee-san/RustScan", "Raises ulimits and scans fast; combine with Nmap -sV.", "ports,scan")

T("zmap", "ZMap", "recon", "Single-packet Internet-wide scanner", "zmap",
  apt("zmap"), apt("zmap"), manual("https://github.com/zmap/zmap"),
  "https://github.com/zmap/zmap", "Very high rate; authorized research networks only.", "ports,scan")

T("hakrawler", "Hakrawler", "recon", "Fast web crawler for endpoint discovery", "hakrawler",
  go("github.com/hakluke/hakrawler"), apt("hakrawler"), go("github.com/hakluke/hakrawler"),
  "https://github.com/hakluke/hakrawler", "Pipe results into httpx or nuclei.", "crawl,web")

T("gospider", "GoSpider", "recon", "Fast web spider written in Go", "gospider",
  go("github.com/jaeles-project/gospider"), apt("gospider"), go("github.com/jaeles-project/gospider"),
  "https://github.com/jaeles-project/gospider", "Use cookies and headers for authenticated crawls.", "crawl,web")

# ── web ──────────────────────────────────────────────────────────────────────
T("burpsuite", "Burp Suite", "web", "Web proxy, scanner and manual testing platform", "burpsuite",
  manual("https://portswigger.net/burp/communitydownload"), apt("burpsuite"),
  alt(choco("burp-suite-free-edition"), manual("https://portswigger.net/burp/communitydownload")),
  "https://portswigger.net/burp", "Community edition is free; install the Pro/Enterprise builds manually.", "proxy,web")

T("zaproxy", "OWASP ZAP", "web", "OWASP Zed Attack Proxy web scanner", "zaproxy",
  alt(snap("zaproxy"), manual("https://www.zaproxy.org/download/")), apt("zaproxy"),
  alt(winget("ZAP.ZAP"), choco("zap")),
  "https://www.zaproxy.org", "GUI and CLI; use a dedicated test browser profile.", "proxy,web")

T("caido", "Caido", "web", "Modern web security testing proxy", "caido",
  manual("https://caido.io/download"), manual("https://caido.io/download"), manual("https://caido.io/download"),
  "https://caido.io", "Commercial tool with a free tier; verify licensing before use.", "proxy,web")

T("mitmproxy", "mitmproxy", "web", "Interactive HTTPS proxy with console and web UI", "mitmproxy",
  apt("mitmproxy"), apt("mitmproxy"), alt(winget("mitmproxy.mitmproxy"), pipx("mitmproxy")),
  "https://mitmproxy.org", "Trust its CA only in test VMs or dedicated profiles.", "proxy,tls")

T("commix", "Commix", "web", "Automated OS command injection exploitation", "commix",
  pipx("commix"), apt("commix"), manual("https://github.com/commixproject/commix"),
  "https://github.com/commixproject/commix", "Authorized targets only.", "injection,web")

T("xsstrike", "XSStrike", "web", "XSS detection and exploitation suite", "xsstrike",
  manual("https://github.com/s0md3v/XSStrike"), apt("xsstrike"), manual("https://github.com/s0md3v/XSStrike"),
  "https://github.com/s0md3v/XSStrike", "Python 3; clone and install requirements manually.", "xss,web")

T("dalfox", "Dalfox", "web", "Fast XSS scanner and parameter analysis", "dalfox",
  go("github.com/hahwul/dalfox/v2"), apt("dalfox"), go("github.com/hahwul/dalfox/v2"),
  "https://github.com/hahwul/dalfox", "Use a headless browser for DOM XSS checks.", "xss,web")

T("arjun", "Arjun", "web", "HTTP parameter discovery for hidden inputs", "arjun",
  apt("arjun"), apt("arjun"), pipx("arjun"),
  "https://github.com/s0md3v/Arjun", "Works with request exports from Burp or Caido.", "params,web")

T("paramspider", "ParamSpider", "web", "Mine parameters from web archives", "paramspider",
  manual("https://github.com/devanshbatham/ParamSpider"), apt("paramspider"), manual("https://github.com/devanshbatham/ParamSpider"),
  "https://github.com/devanshbatham/ParamSpider", "Combine with Arjun or ffuf.", "params,osint")

T("kiterunner", "Kiterunner", "web", "Context-aware content discovery for APIs and routes", "kiterunner",
  go("github.com/assetnote/kiterunner/cmd/kiterunner"), manual("https://github.com/assetnote/kiterunner/releases"),
  go("github.com/assetnote/kiterunner/cmd/kiterunner"),
  "https://github.com/assetnote/kiterunner", "Release binaries are named kr; go install produces kiterunner. Rules and wordlists ship separately.", "api,fuzz,kr")

T("wfuzz", "Wfuzz", "web", "Web application bruteforcer and fuzzer", "wfuzz",
  apt("wfuzz"), apt("wfuzz"), pipx("wfuzz"),
  "https://github.com/xmendez/wfuzz", "Powerful but slow; tune concurrency.", "fuzz,web")

T("dirb", "Dirb", "web", "Classic URL bruteforcing tool", "dirb",
  apt("dirb"), apt("dirb"), manual("https://github.com/v0re/dirb"),
  "https://github.com/v0re/dirb", "Older but still useful; prefer ffuf or feroxbuster for speed.", "fuzz,web")

T("testssl", "testssl.sh", "web", "TLS and SSL configuration and vulnerability scanner", "testssl.sh",
  apt("testssl.sh"), apt("testssl.sh"), manual("https://github.com/drwetter/testssl.sh"),
  "https://testssl.sh", "Works best from Linux or WSL; checks many legacy protocols.", "tls,scan")

T("sslscan", "SSLScan", "web", "TLS configuration and cipher scanner", "sslscan",
  apt("sslscan"), apt("sslscan"), scoop("sslscan"),
  "https://github.com/rbsec/sslscan", "Fast first pass; follow with testssl.sh.", "tls,scan")

T("sslyze", "SSLyze", "web", "Fast TLS scanner with a Python API", "sslyze",
  pipx("sslyze"), apt("sslyze"), pipx("sslyze"),
  "https://github.com/nabla-c0d3/sslyze", "Good for automation and CI checks.", "tls,scan")

T("wpscan", "WPScan", "web", "WordPress vulnerability scanner", "wpscan",
  gem("wpscan"), apt("wpscan"), gem("wpscan"),
  "https://wpscan.com", "Needs an API token for vulnerability data.", "wordpress,web")

T("joomscan", "JoomScan", "web", "OWASP Joomla vulnerability scanner", "joomscan",
  manual("https://github.com/OWASP/joomscan"), apt("joomscan"), manual("https://github.com/OWASP/joomscan"),
  "https://github.com/OWASP/joomscan", "Perl-based; run on Linux or WSL.", "joomla,web")

T("droopescan", "Droopescan", "web", "Scanner for Drupal, WordPress and other CMSes", "droopescan",
  pipx("droopescan"), pipx("droopescan"), pipx("droopescan"),
  "https://github.com/SamJoan/droopescan", "Plugin coverage varies by CMS version.", "cms,web")

T("eyewitness", "EyeWitness", "web", "Web screenshot and server header triage", "eyewitness",
  pipx("eyewitness"), apt("eyewitness"), manual("https://github.com/RedSiege/EyeWitness"),
  "https://github.com/RedSiege/EyeWitness", "Headless browser setup is required.", "screenshot,web")

T("gowitness", "gowitness", "web", "Web screenshot utility with a Chrome backend", "gowitness",
  go("github.com/sensepost/gowitness"), apt("gowitness"), go("github.com/sensepost/gowitness"),
  "https://github.com/sensepost/gowitness", "Needs Chrome or Chromium installed.", "screenshot,web")

T("httprobe", "httprobe", "web", "Probe a list of domains for live HTTP and HTTPS", "httprobe",
  go("github.com/tomnomnom/httprobe"), apt("httprobe"), go("github.com/tomnomnom/httprobe"),
  "https://github.com/tomnomnom/httprobe", "Simple stdin filter; pair with subfinder.", "http,probe")

T("aquatone", "Aquatone", "web", "Visual inspection of many web hosts", "aquatone",
  go("github.com/michenriksen/aquatone"), manual("https://github.com/michenriksen/aquatone"),
  go("github.com/michenriksen/aquatone"),
  "https://github.com/michenriksen/aquatone", "Screenshots need Chrome; project is in maintenance mode.", "screenshot,web")

T("websocat", "websocat", "web", "Command-line WebSocket client and relay", "websocat",
  cargo("websocat"), manual("https://github.com/vi/websocat/releases"), cargo("websocat"),
  "https://github.com/vi/websocat", "Useful for testing WebSocket endpoints.", "websocket,proxy")

T("jwt-tool", "JWT Tool", "web", "JWT security testing and cracking", "jwt_tool",
  manual("https://github.com/ticarpi/jwt_tool"), manual("https://github.com/ticarpi/jwt_tool"), manual("https://github.com/ticarpi/jwt_tool"),
  "https://github.com/ticarpi/jwt_tool", "Clone and install requirements; run jwt_tool.py. Test only tokens issued to you.", "jwt,web")

# ── network ──────────────────────────────────────────────────────────────────
T("wireshark", "Wireshark", "network", "GUI protocol analyzer and packet capture", "wireshark",
  apt("wireshark"), apt("wireshark"), alt(winget("WiresharkFoundation.Wireshark"), choco("wireshark")),
  "https://www.wireshark.org", "Add your user to the wireshark group to capture without root.", "capture,protocols")

T("tshark", "tshark", "network", "CLI packet capture and protocol analysis", "tshark",
  apt("tshark"), apt("tshark"), alt(winget("WiresharkFoundation.Wireshark"), choco("wireshark")),
  "https://www.wireshark.org", "CLI companion to Wireshark; needs capture permissions.", "capture,cli")

T("tcpdump", "tcpdump", "network", "Classic command-line packet capture", "tcpdump",
  apt("tcpdump"), apt("tcpdump"), manual("https://www.tcpdump.org"),
  "https://www.tcpdump.org", "Needs root or capture permissions; always use a BPF filter.", "capture,cli")

T("ngrep", "ngrep", "network", "Grep-like packet payload matching", "ngrep",
  apt("ngrep"), apt("ngrep"), manual("https://github.com/jpr5/ngrep"),
  "https://github.com/jpr5/ngrep", "Needs capture permissions.", "capture,cli")

T("socat", "socat", "network", "Versatile relay for TCP, UDP, TLS and UNIX sockets", "socat",
  apt("socat"), apt("socat"), "-",
  "http://www.dest-unreach.org/socat/", "Windows builds are unofficial; use WSL or a Linux VM. Double-check every direction; socat is easy to misconfigure.", "relay,tunnel")

T("netcat", "Netcat", "network", "TCP/IP swiss army knife for debugging and transfers", "nc",
  apt("netcat-openbsd"), apt("netcat-openbsd"), choco("netcat"),
  "https://nc110.sourceforge.io", "Listeners can expose a shell; never bind to untrusted networks.", "tcp,debug")

T("ncat", "Ncat", "network", "Nmap netcat with TLS and access control", "ncat",
  apt("ncat"), apt("ncat"), alt(winget("Insecure.Nmap"), choco("nmap")),
  "https://nmap.org/ncat/", "Ships with Nmap on Windows.", "tcp,tls")

T("chisel", "Chisel", "network", "TCP/UDP tunnel over HTTP", "chisel",
  go("github.com/jpillora/chisel"), apt("chisel"), go("github.com/jpillora/chisel"),
  "https://github.com/jpillora/chisel", "Use only on infrastructure you control.", "tunnel,http")

T("bettercap", "BetterCAP", "network", "MITM, network recon and Wi-Fi attack framework", "bettercap",
  apt("bettercap"), apt("bettercap"), manual("https://github.com/bettercap/bettercap/releases"),
  "https://www.bettercap.org", "Wi-Fi attacks need an external monitor-mode adapter.", "mitm,wifi")

T("ettercap", "Ettercap", "network", "Classic MITM and protocol analysis suite", "ettercap",
  apt("ettercap-graphical"), apt("ettercap-graphical"), manual("https://github.com/Ettercap/ettercap"),
  "https://www.ettercap-project.org", "ARP spoofing breaks networks; lab use only.", "mitm,arp")

T("responder", "Responder", "network", "LLMNR, NBT-NS and mDNS poisoner", "responder",
  manual("https://github.com/lgandx/Responder"), apt("responder"), manual("https://github.com/lgandx/Responder"),
  "https://github.com/lgandx/Responder", "Authorized internal engagements only; capturing hashes is sensitive.", "ad,poison")

T("suricata", "Suricata", "network", "IDS, IPS and network threat detection engine", "suricata",
  apt("suricata"), apt("suricata"), manual("https://suricata.io/download/"),
  "https://suricata.io", "Run on mirrored traffic or pcaps; tuning is hardware-sensitive.", "ids,defense")

T("zeek", "Zeek", "network", "Network security monitor and protocol logger", "zeek",
  manual("https://docs.zeek.org/en/current/install.html"), apt("zeek"), manual("https://docs.zeek.org/en/current/install.html"),
  "https://zeek.org", "Use the official repository on Ubuntu; not in the default apt index.", "ids,logs")

T("snort", "Snort", "network", "Open-source intrusion detection and prevention", "snort",
  apt("snort"), apt("snort"), manual("https://www.snort.org/downloads"),
  "https://www.snort.org", "Rule sets require registration for some feeds.", "ids,defense")

T("arp-scan", "arp-scan", "network", "ARP discovery for local IPv4 networks", "arp-scan",
  apt("arp-scan"), apt("arp-scan"), manual("https://github.com/royhills/arp-scan"),
  "https://github.com/royhills/arp-scan", "Layer-2 discovery; needs root and a local subnet.", "arp,discovery")

T("hping3", "hping3", "network", "Custom TCP/IP packet crafting and probing", "hping3",
  apt("hping3"), apt("hping3"), manual("https://github.com/antirez/hping"),
  "https://github.com/antirez/hping", "Raw sockets need root; use responsibly.", "packet,scan")

T("scapy", "Scapy", "network", "Python packet manipulation and sniffing library", "scapy",
  apt("python3-scapy"), apt("python3-scapy"), pipx("scapy"),
  "https://scapy.net", "Import as a Python module; the CLI is a fallback.", "packet,python")

T("macchanger", "MACChanger", "network", "View and change network interface MAC addresses", "macchanger",
  apt("macchanger"), apt("macchanger"), manual("https://github.com/alobbs/macchanger"),
  "https://github.com/alobbs/macchanger", "Bring the interface down first; some drivers ignore changes.", "mac,privacy")

T("proxychains", "ProxyChains", "network", "Force TCP connections through SOCKS or HTTP proxies", "proxychains4",
  apt("proxychains4"), apt("proxychains4"), manual("https://github.com/haad/proxychains"),
  "https://github.com/haad/proxychains", "DNS proxying needs proxy_dns; not all tools cooperate.", "proxy,pivot")

T("sshuttle", "sshuttle", "network", "VPN-like TCP forwarding over SSH", "sshuttle",
  apt("sshuttle"), apt("sshuttle"), pipx("sshuttle"),
  "https://github.com/sshuttle/sshuttle", "Needs a shell on the remote host; no root required locally.", "vpn,pivot")

T("iodine", "iodine", "network", "DNS tunnelling for IPv4 over a DNS server", "iodine",
  apt("iodine"), apt("iodine"), manual("https://github.com/yarrick/iodine"),
  "https://github.com/yarrick/iodine", "Requires control of a domain and server; slow by design.", "dns,tunnel")

T("ligolo-ng", "Ligolo-ng", "network", "TUN-based pivoting with a lightweight agent", "ligolo-ng",
  manual("https://github.com/nicocha30/ligolo-ng/releases"), apt("ligolo-ng"),
  manual("https://github.com/nicocha30/ligolo-ng/releases"),
  "https://github.com/nicocha30/ligolo-ng", "Kali packages both agent and proxy; elsewhere use the release binaries and create a TUN interface.", "pivot,tunnel")

T("mtr", "MTR", "network", "Combined traceroute and ping diagnostics", "mtr",
  apt("mtr-tiny"), apt("mtr-tiny"), choco("winmtr"),
  "https://github.com/traviscross/mtr", "WinMTR is the Windows GUI equivalent. Interactive by default; use -r for reports.", "traceroute,diagnostics")

T("iperf3", "iperf3", "network", "Network throughput and jitter testing", "iperf3",
  apt("iperf3"), apt("iperf3"), choco("iperf3"),
  "https://software.es.net/iperf/", "Run one side as a server; test only your own links.", "bandwidth,test")

T("termshark", "Termshark", "network", "Terminal UI for tshark packet analysis", "termshark",
  go("github.com/gcla/termshark/v2/cmd/termshark"), apt("termshark"), scoop("termshark"),
  "https://github.com/gcla/termshark", "A tshark-compatible capture tool is still required.", "capture,tui")

T("bandwhich", "bandwhich", "network", "Per-process network bandwidth monitor", "bandwhich",
  cargo("bandwhich"), apt("bandwhich"), cargo("bandwhich"),
  "https://github.com/imsnif/bandwhich", "Needs raw socket privileges on some systems.", "bandwidth,monitor")

# ── wireless ──────────────────────────────────────────────────────────────────
T("aircrack-ng", "Aircrack-ng", "wireless", "Wi-Fi capture, cracking and injection suite", "aircrack-ng",
  apt("aircrack-ng"), apt("aircrack-ng"), manual("https://www.aircrack-ng.org"),
  "https://www.aircrack-ng.org", "External monitor-mode adapter required; built-in cards rarely support it.", "wifi,crack")

T("airgeddon", "Airgeddon", "wireless", "Multi-use Wi-Fi auditing shell script", "airgeddon",
  manual("https://github.com/v1s1t0r1sh3r3/airgeddon"), apt("airgeddon"), manual("https://github.com/v1s1t0r1sh3r3/airgeddon"),
  "https://github.com/v1s1t0r1sh3r3/airgeddon", "Needs many companion tools; run on Kali or WSL with an external adapter.", "wifi,framework")

T("wifite", "Wifite", "wireless", "Automated wireless attack wrapper", "wifite",
  apt("wifite"), apt("wifite"), manual("https://github.com/derv82/wifite2"),
  "https://github.com/derv82/wifite2", "Automates deauth and handshake capture; lab networks only.", "wifi,automation")

T("kismet", "Kismet", "wireless", "Wireless detector, sniffer and IDS", "kismet",
  manual("https://www.kismetwireless.net/packages/"), apt("kismet"), manual("https://www.kismetwireless.net"),
  "https://www.kismetwireless.net", "Supports monitor mode and multiple adapters.", "wifi,ids")

T("reaver", "Reaver", "wireless", "WPS PIN attack tool", "reaver",
  apt("reaver"), apt("reaver"), manual("https://github.com/t6x/reaver-wps-fork-t6x"),
  "https://github.com/t6x/reaver-wps-fork-t6x", "External monitor-mode adapter required; WPS must be enabled.", "wps,wifi")

T("pixiewps", "Pixiewps", "wireless", "Offline WPS pixie-dust attack helper", "pixiewps",
  apt("pixiewps"), apt("pixiewps"), manual("https://github.com/wiire-a/pixiewps"),
  "https://github.com/wiire-a/pixiewps", "Used with reaver; results depend on the AP chipset.", "wps,wifi")

T("bully", "Bully", "wireless", "WPS brute-force tool written in C", "bully",
  apt("bully"), apt("bully"), manual("https://github.com/aanarchyy/bully"),
  "https://github.com/aanarchyy/bully", "External adapter and WPS-enabled AP required.", "wps,wifi")

T("cowpatty", "coWPAtty", "wireless", "WPA-PSK dictionary attack tool", "cowpatty",
  apt("cowpatty"), apt("cowpatty"), manual("https://github.com/joswr1ght/cowpatty"),
  "https://github.com/joswr1ght/cowpatty", "Needs a captured handshake and a good wordlist.", "wifi,wpa")

T("mdk4", "MDK4", "wireless", "Wi-Fi denial-of-service and fuzzing tool", "mdk4",
  apt("mdk4"), apt("mdk4"), manual("https://github.com/aircrack-ng/mdk4"),
  "https://github.com/aircrack-ng/mdk4", "Can disrupt nearby networks; authorized lab use only.", "wifi,dos")

T("hcxdumptool", "hcxdumptool", "wireless", "Capture WPA handshakes and PMKID data", "hcxdumptool",
  apt("hcxdumptool"), apt("hcxdumptool"), manual("https://github.com/ZerBea/hcxdumptool"),
  "https://github.com/ZerBea/hcxdumptool", "Pairs with hcxtools and hashcat mode 22000.", "wifi,capture")

T("hcxtools", "hcxtools", "wireless", "Convert and inspect Wi-Fi capture files", "hcxpcapngtool",
  apt("hcxtools"), apt("hcxtools"), manual("https://github.com/ZerBea/hcxtools"),
  "https://github.com/ZerBea/hcxtools", "Converts captures for hashcat and john.", "wifi,convert")

T("hostapd", "hostapd", "wireless", "IEEE 802.11 access point and authenticator", "hostapd",
  apt("hostapd"), apt("hostapd"), manual("https://w1.fi/hostapd/"),
  "https://w1.fi/hostapd/", "Useful for rogue-AP labs; can disrupt production Wi-Fi.", "wifi,ap")

T("wifiphisher", "Wifiphisher", "wireless", "Rogue access point and phishing framework", "wifiphisher",
  manual("https://github.com/wifiphisher/wifiphisher"), apt("wifiphisher"), manual("https://github.com/wifiphisher/wifiphisher"),
  "https://github.com/wifiphisher/wifiphisher", "Social-engineering only with explicit authorization.", "wifi,phishing")

T("fluxion", "Fluxion", "wireless", "WPA handshake and captive-portal attack automation", "fluxion",
  manual("https://github.com/FluxionNetwork/fluxion"), apt("fluxion"), manual("https://github.com/FluxionNetwork/fluxion"),
  "https://github.com/FluxionNetwork/fluxion", "Highly disruptive; lab use only.", "wifi,phishing")

# ── exploitation ─────────────────────────────────────────────────────────────
T("metasploit", "Metasploit Framework", "exploitation", "Exploit development and exploitation console", "msfconsole",
  manual("https://docs.metasploit.com/docs/using-metasploit/getting-started/nightly-installers.html"),
  apt("metasploit-framework"),
  manual("https://www.metasploit.com/download"),
  "https://www.metasploit.com", "Kali ships it by default; other systems use the official installer.", "framework,exploit")

T("exploitdb", "Exploit-DB", "exploitation", "Local Exploit-DB mirror with searchsploit", "searchsploit",
  manual("https://gitlab.com/exploit-database/exploitdb"), apt("exploitdb"), manual("https://gitlab.com/exploit-database/exploitdb"),
  "https://www.exploit-db.com", "Exploit code is historical; read before running.", "exploit,search")

T("beef-xss", "BeEF", "exploitation", "Browser exploitation framework", "beef-xss",
  manual("https://github.com/beefproject/beef"), apt("beef-xss"), manual("https://github.com/beefproject/beef"),
  "https://beefproject.com", "Hooks browsers; authorized targets only.", "browser,framework")

T("sliver", "Sliver", "exploitation", "Adversary simulation C2 framework", "sliver-server",
  manual("https://github.com/BishopFox/sliver/releases"), apt("sliver"),
  manual("https://github.com/BishopFox/sliver/releases"),
  "https://github.com/BishopFox/sliver", "Kali packages the server and client; elsewhere use the release binaries with isolated infrastructure.", "c2,adversary")

T("routersploit", "RouterSploit", "exploitation", "Exploitation framework for embedded devices", "rsf",
  pipx("routersploit"), pipx("routersploit"), pipx("routersploit"),
  "https://github.com/threat9/routersploit", "Only test devices you own.", "router,iot")

T("pwntools", "Pwntools", "exploitation", "CTF and exploit development toolkit", "pwn",
  apt("python3-pwntools"), apt("python3-pwntools"), pipx("pwntools"),
  "https://github.com/Gallopsled/pwntools", "Python library plus CLI; great for pwn challenges.", "ctf,exploit")

T("pwncat-cs", "pwncat-cs", "exploitation", "Reverse-shell handler and post-exploitation platform", "pwncat-cs",
  pipx("pwncat-cs"), pipx("pwncat-cs"), pipx("pwncat-cs"),
  "https://github.com/calebstewart/pwncat", "Linux-centric modules; use isolated test VMs.", "shell,post")

T("ropper", "Ropper", "exploitation", "Find ROP gadgets and build chains", "ropper",
  pipx("ropper"), pipx("ropper"), pipx("ropper"),
  "https://github.com/sashs/Ropper", "Supports many executable formats.", "rop,binary")

T("ropgadget", "ROPgadget", "exploitation", "Search binaries for ROP gadgets", "ROPgadget",
  pipx("ROPgadget"), pipx("ROPgadget"), pipx("ROPgadget"),
  "https://github.com/JonathanSalwan/ROPgadget", "Useful with pwntools and gdb.", "rop,binary")

T("one-gadget", "one_gadget", "exploitation", "Find one-shot execve gadgets in libc", "one_gadget",
  gem("one_gadget"), gem("one_gadget"), gem("one_gadget"),
  "https://github.com/david942j/one_gadget", "Ruby gem; version must match the target libc.", "pwn,libc")

T("havoc", "Havoc", "exploitation", "Modern C2 framework for red-team labs", "havoc",
  manual("https://github.com/HavocFramework/Havoc"), manual("https://github.com/HavocFramework/Havoc"),
  manual("https://github.com/HavocFramework/Havoc"),
  "https://github.com/HavocFramework/Havoc", "Build from source; isolated lab infrastructure only.", "c2,redteam")

T("mythic", "Mythic", "exploitation", "Pluggable C2 framework with a web UI", "mythic",
  manual("https://github.com/its-a-feature/Mythic"), manual("https://github.com/its-a-feature/Mythic"),
  manual("https://github.com/its-a-feature/Mythic"),
  "https://github.com/its-a-feature/Mythic", "Docker-based; heavy footprint.", "c2,redteam")

# ── credentials ──────────────────────────────────────────────────────────────
T("hashcat", "Hashcat", "credentials", "GPU and CPU password recovery", "hashcat",
  apt("hashcat"), apt("hashcat"), choco("hashcat"),
  "https://hashcat.net/hashcat/", "Use a strong GPU for real workloads; keep hashes authorized.", "crack,password")

T("john", "John the Ripper", "credentials", "Password cracker with many hash formats", "john",
  apt("john"), apt("john"), manual("https://www.openwall.com/john/"),
  "https://www.openwall.com/john/", "The Ubuntu package is the community jumbo build. Windows builds are on the Openwall page; WSL works too.", "crack,password")

T("hydra", "Hydra", "credentials", "Fast network login brute-forcer", "hydra",
  apt("hydra"), apt("hydra"), choco("hydra"),
  "https://github.com/vanhauser-thc/thc-hydra", "Authorized accounts and services only.", "bruteforce,login")

T("medusa", "Medusa", "credentials", "Parallel modular login brute-forcer", "medusa",
  apt("medusa"), apt("medusa"), manual("https://github.com/jmk-foofus/medusa"),
  "https://github.com/jmk-foofus/medusa", "Similar scope to Hydra; watch lockout policies.", "bruteforce,login")

T("patator", "Patator", "credentials", "Multi-purpose brute-forcer with modules", "patator",
  apt("patator"), apt("patator"), pipx("patator"),
  "https://github.com/lanjelot/patator", "Flexible but slower than Hydra for simple cases.", "bruteforce,login")

T("crunch", "Crunch", "credentials", "Custom wordlist generator", "crunch",
  apt("crunch"), apt("crunch"), manual("https://sourceforge.net/projects/crunch-wordlist/"),
  "https://sourceforge.net/projects/crunch-wordlist/", "Large keyspaces explode quickly; start small.", "wordlist,password")

T("cewl", "CeWL", "credentials", "Generate wordlists by spidering a website", "cewl",
  apt("cewl"), apt("cewl"), "-",
  "https://github.com/digininja/CeWL", "Ruby-based; run in WSL on Windows. Respect robots.txt and rate limits.", "wordlist,web")

T("seclists", "SecLists", "credentials", "Curated security wordlists and payloads", "seclists",
  manual("https://github.com/danielmiessler/SecLists"), apt("seclists"), manual("https://github.com/danielmiessler/SecLists"),
  "https://github.com/danielmiessler/SecLists", "Large collection; clone or install from Kali on Ubuntu.", "wordlist,payloads")

T("wordlists", "Kali wordlists", "credentials", "Kali rockyou and common wordlists", "wordlists",
  manual("https://www.kali.org/tools/wordlists/"), apt("wordlists"), manual("https://www.kali.org/tools/wordlists/"),
  "https://www.kali.org/tools/wordlists/", "Kali convenience package; Ubuntu users can use SecLists.", "wordlist,password")

T("ophcrack", "Ophcrack", "credentials", "Windows password cracker using rainbow tables", "ophcrack",
  apt("ophcrack"), apt("ophcrack"), manual("https://ophcrack.sourceforge.io"),
  "https://ophcrack.sourceforge.io", "Rainbow tables are large; LM/NTLM only.", "windows,password")

T("chntpw", "chntpw", "credentials", "Offline Windows SAM password editor", "chntpw",
  apt("chntpw"), apt("chntpw"), manual("https://pogostick.net/~pnh/ntpasswd/"),
  "https://pogostick.net/~pnh/ntpasswd/", "Edit a copy of the hive; back it up first.", "windows,password")

T("samdump2", "samdump2", "credentials", "Dump Windows SAM hashes from hive files", "samdump2",
  apt("samdump2"), apt("samdump2"), manual("https://sourceforge.net/projects/ophcrack/files/samdump2/"),
  "https://sourceforge.net/projects/ophcrack/files/samdump2/", "Offline hive analysis only.", "windows,hash")

T("hashid", "HashID", "credentials", "Identify hash types from their format", "hashid",
  apt("hashid"), apt("hashid"), pipx("hashid"),
  "https://github.com/psypherium/hashID", "Fast first pass before hashcat or john.", "hash,identify")

T("fcrackzip", "fcrackzip", "credentials", "ZIP password recovery", "fcrackzip",
  apt("fcrackzip"), apt("fcrackzip"), "-",
  "https://github.com/hyc/fcrackzip", "No maintained Windows build; use hashcat or WSL. Legacy ZIP only; use hashcat or john for modern formats.", "zip,password")

T("pdfcrack", "pdfcrack", "credentials", "PDF password recovery", "pdfcrack",
  apt("pdfcrack"), apt("pdfcrack"), choco("pdfcrack"),
  "https://github.com/ronan-git/pdfcrack", "Older PDF encryption only; check the revision.", "pdf,password")

T("johnny", "Johnny", "credentials", "Qt GUI for John the Ripper", "johnny",
  manual("https://github.com/openwall/johnny"), apt("johnny"), manual("https://github.com/openwall/johnny"),
  "https://github.com/openwall/johnny", "GUI wrapper; John must be installed separately.", "gui,password")

T("mimikatz", "Mimikatz", "credentials", "Windows credential extraction toolkit", "mimikatz",
  manual("https://github.com/gentilkiwi/mimikatz"), manual("https://github.com/gentilkiwi/mimikatz"),
  manual("https://github.com/gentilkiwi/mimikatz"),
  "https://github.com/gentilkiwi/mimikatz", "Windows-only; heavily flagged by AV/EDR. Authorized labs only.", "windows,credentials")

# ── active directory ─────────────────────────────────────────────────────────
T("bloodhound", "BloodHound", "ad", "Active Directory attack-path graph analysis", "bloodhound",
  manual("https://github.com/SpecterOps/BloodHound"), apt("bloodhound"),
  manual("https://github.com/SpecterOps/BloodHound"),
  "https://github.com/SpecterOps/BloodHound", "Needs Neo4j; use BloodHound CE in Docker on Ubuntu.", "ad,graph")

T("sharphound", "SharpHound", "ad", "BloodHound data collector for Windows", "SharpHound",
  manual("https://github.com/SpecterOps/SharpHound"), apt("sharphound"), manual("https://github.com/SpecterOps/SharpHound"),
  "https://github.com/SpecterOps/SharpHound", "Collector only; run from an authorized domain host.", "ad,collector")

T("neo4j", "Neo4j", "ad", "Graph database used by BloodHound", "neo4j",
  manual("https://neo4j.com/docs/operations-manual/current/installation/linux/"), apt("neo4j"),
  manual("https://neo4j.com/download/"),
  "https://neo4j.com", "Use the official repository or Docker on Ubuntu.", "graph,database")

T("impacket", "Impacket", "ad", "Python network protocol toolkit for AD and SMB", "impacket-secretsdump",
  apt("python3-impacket"), apt("python3-impacket"), pipx("impacket"),
  "https://github.com/fortra/impacket", "Provides secretsdump, psexec, smbserver and many more.", "ad,smb")

T("netexec", "NetExec", "ad", "Swiss-army knife for network and AD pentesting", "nxc",
  manual("https://github.com/Pennyw0rth/NetExec"), apt("netexec"), manual("https://github.com/Pennyw0rth/NetExec"),
  "https://github.com/Pennyw0rth/NetExec", "Install from source or pipx; Kali has a package. Successor to CrackMapExec; credentials required.", "ad,smb")

T("mitm6", "mitm6", "ad", "DHCPv6-based IPv4 poisoning for AD testing", "mitm6",
  pipx("mitm6"), apt("mitm6"), pipx("mitm6"),
  "https://github.com/dirkjanm/mitm6", "Lab and authorized AD only.", "ad,poison")

T("certipy-ad", "Certipy", "ad", "AD Certificate Services enumeration and abuse", "certipy",
  pipx("certipy-ad"), apt("certipy-ad"), pipx("certipy-ad"),
  "https://github.com/ly4k/Certipy", "Requires reachable AD CS and valid credentials.", "ad,adcs")

T("kerbrute", "Kerbrute", "ad", "Kerberos pre-auth enumeration and spraying", "kerbrute",
  go("github.com/ropnop/kerbrute"), manual("https://github.com/ropnop/kerbrute/releases"), go("github.com/ropnop/kerbrute"),
  "https://github.com/ropnop/kerbrute", "Account lockout policies apply; slow down.", "ad,kerberos")

T("rubeus", "Rubeus", "ad", "Kerberos abuse toolkit for Windows", "Rubeus",
  manual("https://github.com/GhostPack/Rubeus"), manual("https://github.com/GhostPack/Rubeus"), manual("https://github.com/GhostPack/Rubeus"),
  "https://github.com/GhostPack/Rubeus", "Windows-only; compile from source or use a release.", "ad,kerberos")

T("powerview", "PowerView", "ad", "PowerShell AD enumeration and abuse", "PowerView",
  manual("https://github.com/PowerShellMafia/PowerSploit"), manual("https://github.com/PowerShellMafia/PowerSploit"),
  manual("https://github.com/PowerShellMafia/PowerSploit"),
  "https://github.com/PowerShellMafia/PowerSploit", "Windows PowerShell; heavily flagged by EDR.", "ad,powershell")

T("adidnsdump", "adidnsdump", "ad", "Dump and inspect AD-integrated DNS records", "adidnsdump",
  pipx("adidnsdump"), pipx("adidnsdump"), pipx("adidnsdump"),
  "https://github.com/dirkjanm/adidnsdump", "Needs valid domain credentials.", "ad,dns")

T("windapsearch", "windapsearch", "ad", "LDAP enumeration for Active Directory", "windapsearch",
  manual("https://github.com/ropnop/windapsearch/releases"), manual("https://github.com/ropnop/windapsearch/releases"), manual("https://github.com/ropnop/windapsearch/releases"),
  "https://github.com/ropnop/windapsearch", "Go binary; download a release, it is not on PyPI.", "ad,ldap")

T("ldeep", "ldeep", "ad", "In-depth LDAP enumeration utility", "ldeep",
  pipx("ldeep"), apt("ldeep"), pipx("ldeep"),
  "https://github.com/franc-pentest/ldeep", "Good for large AD environments.", "ad,ldap")

T("donpapi", "DonPAPI", "ad", "Remote DPAPI secrets collection", "donpapi",
  pipx("donpapi"), pipx("donpapi"), pipx("donpapi"),
  "https://github.com/login-securite/DonPAPI", "Requires admin rights on targets; authorized only.", "ad,secrets")

T("gpp-decrypt", "gpp-decrypt", "ad", "Decrypt Group Policy Preferences passwords", "gpp-decrypt",
  manual("https://github.com/t0thSk/gpp-decrypt"), apt("gpp-decrypt"), manual("https://github.com/t0thSk/gpp-decrypt"),
  "https://github.com/t0thSk/gpp-decrypt", "Legacy cpassword exposure; patch after assessment.", "ad,gpp")

T("ldap-utils", "OpenLDAP utilities", "ad", "ldapsearch, ldapmodify and related tools", "ldapsearch",
  apt("ldap-utils"), apt("ldap-utils"), manual("https://www.openldap.org/software/download/"),
  "https://www.openldap.org", "Use LDAPS or StartTLS when possible.", "ldap,ad")

T("smbmap", "SMBMap", "ad", "SMB share enumeration and permission checks", "smbmap",
  apt("smbmap"), apt("smbmap"), pipx("smbmap"),
  "https://github.com/ShawnDEvans/smbmap", "Credentials required; authorized domains only.", "smb,ad")

T("smbclient", "smbclient", "ad", "SMB/CIFS client for share and file access", "smbclient",
  apt("smbclient"), apt("smbclient"), manual("https://www.samba.org"),
  "https://www.samba.org", "Useful for verifying share permissions.", "smb,ad")

T("enum4linux-ng", "enum4linux-ng", "ad", "Next-generation SMB and AD enumeration", "enum4linux-ng",
  manual("https://github.com/cddmp/enum4linux-ng"), apt("enum4linux-ng"), manual("https://github.com/cddmp/enum4linux-ng"),
  "https://github.com/cddmp/enum4linux-ng", "Wraps rpcclient, net and ldapsearch.", "smb,ad")

T("evil-winrm", "Evil-WinRM", "ad", "WinRM shell with file transfer and script loading", "evil-winrm",
  gem("evil-winrm"), apt("evil-winrm"), gem("evil-winrm"),
  "https://github.com/Hackplayers/evil-winrm", "Needs valid credentials and WinRM enabled.", "winrm,ad")

# ── reversing ────────────────────────────────────────────────────────────────
T("ghidra", "Ghidra", "reversing", "NSA software reverse engineering suite", "ghidra",
  manual("https://github.com/NationalSecurityAgency/ghidra/releases"), apt("ghidra"),
  choco("ghidra"),
  "https://ghidra-sre.org", "Java-based GUI and CLI; the package pulls a JDK.", "decompile,re")

T("radare2", "Radare2", "reversing", "Scriptable reverse engineering framework", "r2",
  apt("radare2"), apt("radare2"), choco("radare2"),
  "https://rada.re/n/", "Steep learning curve; plugins are separate.", "re,binary")

T("rizin", "Rizin", "reversing", "Reverse engineering framework and toolset", "rizin",
  manual("https://rizin.re/pages/downloads/"), apt("rizin"), manual("https://rizin.re/pages/downloads/"),
  "https://rizin.re", "Modern fork of radare2; Cutter is its GUI.", "re,binary")

T("cutter", "Cutter", "reversing", "Qt GUI for Rizin reverse engineering", "cutter",
  manual("https://cutter.re"), manual("https://cutter.re"), manual("https://cutter.re"),
  "https://cutter.re", "AppImage or build from source; uses Rizin.", "gui,re")

T("gdb", "GDB", "reversing", "GNU debugger for native binaries", "gdb",
  apt("gdb"), apt("gdb"), manual("https://www.sourceware.org/gdb/"),
  "https://www.sourceware.org/gdb/", "Pair with pwndbg or gef for exploit work.", "debug,re")

T("pwndbg", "pwndbg", "reversing", "GDB plugin for exploit development", "pwndbg",
  manual("https://github.com/pwndbg/pwndbg"), manual("https://github.com/pwndbg/pwndbg"), manual("https://github.com/pwndbg/pwndbg"),
  "https://github.com/pwndbg/pwndbg", "Install with its setup script; requires GDB.", "gdb,pwn")

T("gef", "GEF", "reversing", "GDB Enhanced Features for exploit developers", "gef",
  manual("https://github.com/hugsy/gef"), manual("https://github.com/hugsy/gef"), manual("https://github.com/hugsy/gef"),
  "https://github.com/hugsy/gef", "Single Python file loaded by GDB.", "gdb,pwn")

T("lldb", "LLDB", "reversing", "LLVM debugger", "lldb",
  apt("lldb"), apt("lldb"), winget("LLVM.LLVM"),
  "https://lldb.llvm.org", "Default debugger on macOS; useful for LLVM targets.", "debug,re")

T("strace", "strace", "reversing", "Trace system calls and signals", "strace",
  apt("strace"), apt("strace"), manual("https://strace.io"),
  "https://strace.io", "Linux-only tracing; use ETW or Procmon on Windows.", "trace,syscall")

T("ltrace", "ltrace", "reversing", "Trace library calls of a process", "ltrace",
  apt("ltrace"), apt("ltrace"), manual("https://www.ltrace.org"),
  "https://www.ltrace.org", "Limited on modern hardened binaries.", "trace,library")

T("binutils", "GNU Binutils", "reversing", "objdump, readelf, strings and friends", "objdump",
  apt("binutils"), apt("binutils"), manual("https://www.gnu.org/software/binutils/"),
  "https://www.gnu.org/software/binutils/", "Core CLI toolkit for binary inspection.", "binary,tools")

T("upx", "UPX", "reversing", "Executable packer and unpacker", "upx",
  apt("upx-ucl"), apt("upx-ucl"), choco("upx"),
  "https://upx.github.io", "Packed malware needs unpacking first.", "packer,binary")

T("jadx", "Jadx", "reversing", "Dex to Java decompiler with GUI and CLI", "jadx",
  manual("https://github.com/skylot/jadx/releases"), apt("jadx"),
  alt(winget("skylot.jadx"), choco("jadx")),
  "https://github.com/skylot/jadx", "Provides both GUI and CLI.", "android,decompile")

T("apktool", "Apktool", "reversing", "Android APK decode and rebuild tool", "apktool",
  apt("apktool"), apt("apktool"), choco("apktool"),
  "https://apktool.org", "Needs Java; pair with jadx for readable source.", "android,apk")

T("dex2jar", "dex2jar", "reversing", "Convert Android DEX to Java class files", "d2j-dex2jar",
  manual("https://github.com/pxb1988/dex2jar/releases"), apt("dex2jar"), manual("https://github.com/pxb1988/dex2jar/releases"),
  "https://github.com/pxb1988/dex2jar", "Pair with jd-gui or jadx.", "android,dex")

T("jd-gui", "JD-GUI", "reversing", "Java decompiler GUI", "jd-gui",
  manual("https://github.com/java-decompiler/jd-gui/releases"), apt("jd-gui"), manual("https://github.com/java-decompiler/jd-gui/releases"),
  "https://github.com/java-decompiler/jd-gui", "GUI only; jadx is better for APKs.", "java,gui")

T("frida-tools", "Frida", "reversing", "Dynamic instrumentation CLI", "frida",
  pipx("frida-tools"), pipx("frida-tools"), pipx("frida-tools"),
  "https://frida.re", "Needs a matching frida-server on the target device.", "instrument,mobile")

T("objection", "Objection", "reversing", "Frida-powered mobile runtime exploration", "objection",
  pipx("objection"), pipx("objection"), pipx("objection"),
  "https://github.com/sensepost/objection", "Full access needs a jailbroken or rooted test device.", "mobile,frida")

T("capa", "capa", "reversing", "Identifies capabilities in executables", "capa",
  pipx("flare-capa"), pipx("flare-capa"), pipx("flare-capa"),
  "https://github.com/mandiant/capa", "Rules are separate; best for PE and ELF samples.", "malware,static")

T("floss", "FLOSS", "reversing", "Extracts obfuscated strings from malware", "floss",
  pipx("flare-floss"), pipx("flare-floss"), pipx("flare-floss"),
  "https://github.com/mandiant/flare-floss", "PE-focused; analyze samples in an isolated VM.", "malware,strings")

T("binwalk", "Binwalk", "reversing", "Firmware and binary blob extraction", "binwalk",
  apt("binwalk"), apt("binwalk"), manual("https://github.com/ReFirmLabs/binwalk"),
  "https://github.com/ReFirmLabs/binwalk", "Some extractors are external dependencies.", "firmware,extract")

T("angr", "angr", "reversing", "Binary analysis and symbolic execution framework", "angr",
  manual("https://github.com/angr/angr"), manual("https://github.com/angr/angr"), manual("https://github.com/angr/angr"),
  "https://angr.io", "Python library; install with pip in a virtualenv.", "symbolic,re")

T("aflplusplus", "AFL++", "reversing", "Coverage-guided fuzzer", "afl-fuzz",
  apt("afl++"), apt("afl++"), manual("https://github.com/AFLplusplus/AFLplusplus"),
  "https://github.com/AFLplusplus/AFLplusplus", "Build targets with instrumentation for best results.", "fuzz,re")

T("valgrind", "Valgrind", "reversing", "Memory debugging and profiling suite", "valgrind",
  apt("valgrind"), apt("valgrind"), manual("https://valgrind.org"),
  "https://valgrind.org", "Slow but precise; useful for memory corruption analysis.", "memory,debug")

T("sysinternals", "Sysinternals Suite", "reversing", "Process, autorun and system analysis tools", "procexp",
  manual("https://learn.microsoft.com/sysinternals/"), manual("https://learn.microsoft.com/sysinternals/"),
  alt(winget("Microsoft.Sysinternals"), choco("sysinternals")),
  "https://learn.microsoft.com/sysinternals/", "Windows-only; includes Procmon, Autoruns and TCPView.", "windows,sysinternals")

T("windbg", "WinDbg", "reversing", "Windows kernel and user-mode debugger", "windbg",
  manual("https://learn.microsoft.com/windows-hardware/drivers/debugger/"), manual("https://learn.microsoft.com/windows-hardware/drivers/debugger/"),
  alt(winget("Microsoft.WinDbg"), choco("windbg")),
  "https://learn.microsoft.com/windows-hardware/drivers/debugger/", "Windows-only; Preview is on winget.", "windows,debug")

T("x64dbg", "x64dbg", "reversing", "Open-source Windows debugger", "x64dbg",
  manual("https://x64dbg.com"), manual("https://x64dbg.com"), alt(choco("x64dbg"), manual("https://x64dbg.com")),
  "https://x64dbg.com", "Windows-only; excellent for PE analysis.", "windows,debug")

T("dnspy", "dnSpy", "reversing", ".NET debugger and assembly editor", "dnSpy",
  manual("https://github.com/dnSpy/dnSpy"), manual("https://github.com/dnSpy/dnSpy"), manual("https://github.com/dnSpy/dnSpy"),
  "https://github.com/dnSpy/dnSpy", "Windows-only; archived but still widely used.", "windows,dotnet")

T("detect-it-easy", "Detect It Easy", "reversing", "Packer, compiler and protector identifier", "diec",
  manual("https://github.com/horsicq/Detect-It-Easy"), apt("detect-it-easy"), manual("https://github.com/horsicq/Detect-It-Easy"),
  "https://github.com/horsicq/Detect-It-Easy", "Cross-platform GUI and CLI; great first triage step.", "triage,pe")

# ── forensics ────────────────────────────────────────────────────────────────
T("autopsy", "Autopsy", "forensics", "Graphical digital forensics platform", "autopsy",
  apt("autopsy"), apt("autopsy"), manual("https://www.autopsy.com/download/"),
  "https://www.autopsy.com", "GUI; uses The Sleuth Kit under the hood.", "disk,forensics")

T("sleuthkit", "The Sleuth Kit", "forensics", "Disk image and filesystem forensic analysis", "fls",
  apt("sleuthkit"), apt("sleuthkit"), manual("https://www.sleuthkit.org"),
  "https://www.sleuthkit.org", "Provides fls, istat, icat, mmls and more.", "disk,forensics")

T("volatility3", "Volatility 3", "forensics", "Memory forensics framework", "vol",
  pipx("volatility3"), pipx("volatility3"), pipx("volatility3"),
  "https://github.com/volatilityfoundation/volatility3", "Symbols download on first use.", "memory,forensics")

T("plaso", "Plaso", "forensics", "Super-timeline generation with log2timeline", "log2timeline.py",
  pipx("plaso"), pipx("plaso"), pipx("plaso"),
  "https://github.com/log2timeline/plaso", "Large install; work on evidence copies.", "timeline,forensics")

T("bulk-extractor", "bulk_extractor", "forensics", "Feature extraction from images and pcaps", "bulk_extractor",
  manual("https://github.com/simsong/bulk_extractor"), apt("bulk-extractor"), manual("https://github.com/simsong/bulk_extractor"),
  "https://github.com/simsong/bulk_extractor", "Kali package is in non-free; review outputs for PII.", "carving,forensics")

T("foremost", "Foremost", "forensics", "File carving from disk images", "foremost",
  apt("foremost"), apt("foremost"), manual("https://github.com/korczis/foremost"),
  "https://github.com/korczis/foremost", "Carve to a separate output disk.", "carving,forensics")

T("scalpel", "Scalpel", "forensics", "Fast file carving tool", "scalpel",
  apt("scalpel"), apt("scalpel"), manual("https://github.com/sleuthkit/scalpel"),
  "https://github.com/sleuthkit/scalpel", "Configure the carving database before use.", "carving,forensics")

T("testdisk", "TestDisk", "forensics", "Partition recovery and disk repair", "testdisk",
  apt("testdisk"), apt("testdisk"), choco("testdisk"),
  "https://www.cgsecurity.org/wiki/TestDisk", "Also provides photorec for file recovery.", "recovery,disk")

T("ddrescue", "ddrescue", "forensics", "Data recovery with a map file", "ddrescue",
  apt("gddrescue"), apt("gddrescue"), manual("https://www.gnu.org/software/ddrescue/"),
  "https://www.gnu.org/software/ddrescue/", "Use a write blocker and keep the map log.", "imaging,recovery")

T("dc3dd", "dc3dd", "forensics", "Forensic disk imaging with hashing", "dc3dd",
  apt("dc3dd"), apt("dc3dd"), manual("https://sourceforge.net/projects/dc3dd/"),
  "https://sourceforge.net/projects/dc3dd/", "Use a write blocker and keep a hash log.", "imaging,forensics")

T("guymager", "Guymager", "forensics", "Forensic imaging GUI with verification", "guymager",
  apt("guymager"), apt("guymager"), manual("https://guymager.sourceforge.io"),
  "https://guymager.sourceforge.io", "GUI; writes E01 or raw images with hashes.", "imaging,forensics")

T("ewf-tools", "EWF tools", "forensics", "Read and write Expert Witness Format images", "ewfinfo",
  apt("ewf-tools"), apt("ewf-tools"), manual("https://github.com/libyal/libewf"),
  "https://github.com/libyal/libewf", "Needed for E01 evidence files.", "image,ewf")

T("afflib-tools", "AFFLIB tools", "forensics", "Advanced Forensic Format image tools", "affinfo",
  apt("afflib-tools"), apt("afflib-tools"), manual("https://github.com/sshock/AFFLIBv3"),
  "https://github.com/sshock/AFFLIBv3", "AFF/AFF4 image support.", "image,aff")

T("exiftool", "ExifTool", "forensics", "Metadata extraction for many file types", "exiftool",
  apt("libimage-exiftool-perl"), apt("libimage-exiftool-perl"), choco("exiftool"),
  "https://exiftool.org", "Excellent for documents, images and media metadata.", "metadata,forensics")

T("yara", "YARA", "forensics", "Pattern matching for malware and incident response", "yara",
  apt("yara"), apt("yara"), alt(winget("VirusTotal.YARA"), choco("yara")),
  "https://virustotal.github.io/yara/", "Rules are separate; test performance on large sets.", "malware,rules")

T("ssdeep", "ssdeep", "forensics", "Fuzzy hashing for similarity matching", "ssdeep",
  apt("ssdeep"), apt("ssdeep"), "-",
  "https://ssdeep-project.github.io/ssdeep/", "No native Windows package; use WSL. Useful for clustering related samples.", "hash,malware")

T("hashdeep", "hashdeep", "forensics", "Recursive hashing and audit tool", "hashdeep",
  apt("hashdeep"), apt("hashdeep"), manual("https://github.com/jessek/hashdeep"),
  "https://github.com/jessek/hashdeep", "Keep manifests with the evidence.", "hash,forensics")

T("hexedit", "hexedit", "forensics", "View and edit files in hexadecimal", "hexedit",
  apt("hexedit"), apt("hexedit"), manual("https://rigaux.org/hexedit.html"),
  "https://rigaux.org/hexedit.html", "Simple TUI hex editor.", "hex,editor")

T("oletools", "oletools", "forensics", "Analyze malicious OLE and Office documents", "olevba",
  pipx("oletools"), apt("oletools"), pipx("oletools"),
  "https://github.com/decalage2/oletools", "Provides olevba, oleid, rtfobj and more.", "office,malware")

T("regripper", "RegRipper", "forensics", "Registry hive forensic analysis", "rip.pl",
  apt("regripper"), apt("regripper"), manual("https://github.com/keydet89/RegRipper3.0"),
  "https://github.com/keydet89/RegRipper3.0", "Perl-based; provide the hive and plugin.", "registry,forensics")

T("chainsaw", "Chainsaw", "forensics", "Rapid Windows event log and artefact hunting", "chainsaw",
  manual("https://github.com/WithSecureLabs/chainsaw/releases"), apt("chainsaw"),
  manual("https://github.com/WithSecureLabs/chainsaw/releases"),
  "https://github.com/WithSecureLabs/chainsaw", "Rust binary; use releases on Ubuntu and Windows. Sigma rule support; fast triage of EVTX.", "windows,logs")

T("velociraptor", "Velociraptor", "forensics", "Endpoint visibility and DFIR platform", "velociraptor",
  manual("https://docs.velociraptor.app/downloads/"), manual("https://docs.velociraptor.app/downloads/"),
  manual("https://docs.velociraptor.app/downloads/"),
  "https://docs.velociraptor.app", "Server/agent architecture; deploy only on authorized endpoints.", "dfir,endpoint")

T("osquery", "osquery", "forensics", "SQL-powered endpoint visibility", "osqueryi",
  manual("https://www.osquery.io/downloads/"), manual("https://www.osquery.io/downloads/"),
  alt(winget("osquery.osquery"), choco("osquery")),
  "https://www.osquery.io", "Install from the official repository on Linux; daemon is opt-in.", "endpoint,sql")

T("xmount", "xmount", "forensics", "Cross-mount disk image formats", "xmount",
  apt("xmount"), apt("xmount"), manual("https://github.com/libyal/libxmount"),
  "https://github.com/libyal/libxmount", "Mount E01/AFF/VMDK images as raw or FUSE.", "image,mount")

T("libvshadow-utils", "libvshadow", "forensics", "Access Volume Shadow Snapshot images", "vshadowinfo",
  apt("libvshadow-utils"), apt("libvshadow-utils"), manual("https://github.com/libyal/libvshadow"),
  "https://github.com/libyal/libvshadow", "Useful for offline VSS analysis.", "windows,vss")

# ── defense ──────────────────────────────────────────────────────────────────
T("auditd", "auditd", "defense", "Linux kernel audit daemon", "auditctl",
  apt("auditd"), apt("auditd"), manual("https://github.com/linux-audit/audit-userspace"),
  "https://github.com/linux-audit/audit-userspace", "Define a minimal, tested rule set first.", "linux,audit")

T("apparmor", "AppArmor", "defense", "Mandatory access control for Linux", "aa-status",
  apt("apparmor"), apt("apparmor"), manual("https://apparmor.net"),
  "https://apparmor.net", "Ubuntu ships it; check profiles before enforcing.", "linux,mac")

T("lynis", "Lynis", "defense", "Security auditing and hardening tool", "lynis",
  apt("lynis"), apt("lynis"), manual("https://cisofy.com/lynis/"),
  "https://cisofy.com/lynis/", "Read-only audit by default; review suggestions before applying.", "audit,hardening")

T("rkhunter", "rkhunter", "defense", "Rootkit, backdoor and exploit scanner", "rkhunter",
  apt("rkhunter"), apt("rkhunter"), manual("https://rkhunter.sourceforge.net"),
  "https://rkhunter.sourceforge.net", "Update its database and review false positives.", "rootkit,scan")

T("chkrootkit", "chkrootkit", "defense", "Local rootkit detector", "chkrootkit",
  apt("chkrootkit"), apt("chkrootkit"), manual("http://www.chkrootkit.org"),
  "http://www.chkrootkit.org", "Older signatures; pair with rkhunter and EDR.", "rootkit,scan")

T("clamav", "ClamAV", "defense", "Open-source antivirus and malware scanner", "clamscan",
  apt("clamav"), apt("clamav"), choco("clamav"),
  "https://www.clamav.net", "Run freshclam first; not a replacement for EDR.", "antivirus,scan")

T("ufw", "UFW", "defense", "Uncomplicated firewall front end", "ufw",
  apt("ufw"), apt("ufw"), manual("https://launchpad.net/ufw"),
  "https://launchpad.net/ufw", "Check rules over SSH before enabling to avoid lockout.", "firewall,linux")

T("fail2ban", "Fail2ban", "defense", "Ban hosts that fail authentication repeatedly", "fail2ban-client",
  apt("fail2ban"), apt("fail2ban"), manual("https://github.com/fail2ban/fail2ban"),
  "https://github.com/fail2ban/fail2ban", "Test jails and whitelist management addresses.", "auth,defense")

T("aide", "AIDE", "defense", "File integrity monitoring", "aide",
  apt("aide"), apt("aide"), manual("https://aide.github.io"),
  "https://aide.github.io", "Initialize the database on a known-good state.", "integrity,defense")

T("debsums", "debsums", "defense", "Verify installed Debian package files", "debsums",
  apt("debsums"), apt("debsums"), manual("https://manpages.debian.org/debsums"),
  "https://manpages.debian.org/debsums", "Useful after suspected tampering.", "packages,integrity")

T("unattended-upgrades", "unattended-upgrades", "defense", "Automatic security updates for Debian/Ubuntu", "unattended-upgrade",
  apt("unattended-upgrades"), apt("unattended-upgrades"), manual("https://wiki.debian.org/UnattendedUpgrades"),
  "https://wiki.debian.org/UnattendedUpgrades", "Review the origins list and reboot policy.", "updates,linux")

T("nftables", "nftables", "defense", "Modern Linux packet filtering framework", "nft",
  apt("nftables"), apt("nftables"), manual("https://netfilter.org/projects/nftables/"),
  "https://netfilter.org/projects/nftables/", "Test rules in a VM; a bad rule can lock you out.", "firewall,linux")

T("iptables", "iptables", "defense", "Legacy Linux packet filter", "iptables",
  apt("iptables"), apt("iptables"), manual("https://www.netfilter.org/projects/iptables/"),
  "https://www.netfilter.org", "Prefer nftables on new systems.", "firewall,linux")

T("usbguard", "USBGuard", "defense", "USB device authorization framework", "usbguard",
  apt("usbguard"), apt("usbguard"), manual("https://usbguard.github.io"),
  "https://usbguard.github.io", "Generate a policy before enabling enforcement.", "usb,defense")

T("tripwire", "Tripwire", "defense", "File integrity and change detection", "tripwire",
  apt("tripwire"), apt("tripwire"), manual("https://github.com/Tripwire/tripwire-open-source"),
  "https://github.com/Tripwire/tripwire-open-source", "Initialize its database on a clean system.", "integrity,defense")

T("firejail", "Firejail", "defense", "SUID sandbox for Linux applications", "firejail",
  apt("firejail"), apt("firejail"), manual("https://firejail.wordpress.com"),
  "https://firejail.wordpress.com", "Review profiles per application.", "sandbox,linux")

T("opensnitch", "OpenSnitch", "defense", "Interactive Linux application firewall", "opensnitchd",
  apt("opensnitch"), manual("https://github.com/evilsocket/opensnitch"), manual("https://github.com/evilsocket/opensnitch"),
  "https://github.com/evilsocket/opensnitch", "GUI and daemon; allow rules explicitly.", "firewall,linux")

T("wazuh-agent", "Wazuh agent", "defense", "HIDS, log analysis and integrity monitoring agent", "wazuh-agentd",
  manual("https://documentation.wazuh.com/current/installation-guide/"), manual("https://documentation.wazuh.com/current/installation-guide/"),
  manual("https://documentation.wazuh.com/current/installation-guide/"),
  "https://wazuh.com", "Needs a manager; use the official repository.", "hids,siem")

T("falco", "Falco", "defense", "Runtime security and threat detection", "falco",
  manual("https://falco.org/docs/setup/"), manual("https://falco.org/docs/setup/"), manual("https://falco.org/docs/setup/"),
  "https://falco.org", "eBPF or kernel module; tune rules to reduce noise.", "runtime,kubernetes")

T("sysmon", "Sysmon", "defense", "Windows system activity and event logging", "sysmon",
  manual("https://learn.microsoft.com/sysinternals/downloads/sysmon"), manual("https://learn.microsoft.com/sysinternals/downloads/sysmon"),
  manual("https://learn.microsoft.com/sysinternals/downloads/sysmon"),
  "https://learn.microsoft.com/sysinternals/downloads/sysmon", "Windows-only; deploy with a tested config.", "windows,logging")

# ── privacy ──────────────────────────────────────────────────────────────────
T("tor", "Tor", "privacy", "Anonymity network client", "tor",
  apt("tor"), apt("tor"), alt(winget("TorProject.TorBrowser"), choco("tor-browser")),
  "https://www.torproject.org", "Windows package is Tor Browser; Linux installs the daemon.", "anonymity,network")

T("torbrowser-launcher", "Tor Browser Launcher", "privacy", "Download, verify and launch Tor Browser", "torbrowser-launcher",
  apt("torbrowser-launcher"), apt("torbrowser-launcher"), manual("https://www.torproject.org/download/"),
  "https://www.torproject.org", "Verifies signatures; first launch downloads the browser.", "browser,privacy")

T("mullvad-vpn", "Mullvad VPN", "privacy", "Privacy-focused VPN client", "mullvad",
  manual("https://mullvad.net/en/download/vpn/linux"), manual("https://mullvad.net/en/download/vpn/linux"),
  alt(winget("MullvadVPN.MullvadVPN"), manual("https://mullvad.net/en/download/vpn/windows")),
  "https://mullvad.net", "Paid account required; audit reports are public.", "vpn,privacy")

T("wireguard-tools", "WireGuard tools", "privacy", "WireGuard VPN tunnel management CLI", "wg",
  apt("wireguard-tools"), apt("wireguard-tools"), alt(winget("WireGuard.WireGuard"), choco("wireguard")),
  "https://www.wireguard.com", "Config files are sensitive; keep permissions at 600.", "vpn,network")

T("openvpn", "OpenVPN", "privacy", "OpenVPN client and server", "openvpn",
  apt("openvpn"), apt("openvpn"), alt(winget("OpenVPNTechnologies.OpenVPN"), choco("openvpn")),
  "https://openvpn.net", "Use a provider config or your own PKI.", "vpn,network")

T("keepassxc", "KeePassXC", "privacy", "Offline password manager", "keepassxc",
  apt("keepassxc"), apt("keepassxc"), alt(winget("KeePassXCTeam.KeePassXC"), choco("keepassxc")),
  "https://keepassxc.org", "GUI; keep an offline backup of the database.", "vault,password")

T("bitwarden", "Bitwarden", "privacy", "Encrypted password vault with cloud sync", "bitwarden",
  snap("bitwarden"), manual("https://bitwarden.com/download/"),
  alt(winget("Bitwarden.Bitwarden"), choco("bitwarden")),
  "https://bitwarden.com", "GUI; an account is required.", "vault,password")

T("1password-cli", "1Password CLI", "privacy", "1Password command-line client", "op",
  manual("https://developer.1password.com/docs/cli/get-started/"), manual("https://developer.1password.com/docs/cli/get-started/"),
  alt(winget("AgileBits.1Password.CLI"), choco("1password-cli")),
  "https://1password.com", "Needs the 1Password app and an account.", "vault,cli")

T("cryptomator", "Cryptomator", "privacy", "Transparent encryption for cloud folders", "cryptomator",
  snap("cryptomator"), manual("https://cryptomator.org/downloads/"),
  alt(winget("Cryptomator.Cryptomator"), choco("cryptomator")),
  "https://cryptomator.org", "GUI; store the recovery key safely.", "encryption,cloud")

T("veracrypt", "VeraCrypt", "privacy", "Disk and container encryption", "veracrypt",
  manual("https://www.veracrypt.fr/en/Downloads.html"), manual("https://www.veracrypt.fr/en/Downloads.html"),
  alt(winget("IDRIX.VeraCrypt"), choco("veracrypt")),
  "https://www.veracrypt.fr", "GUI; keep rescue media and backups.", "encryption,disk")

T("gnupg", "GnuPG", "privacy", "OpenPGP encryption and signing", "gpg",
  apt("gnupg"), apt("gnupg"), alt(winget("GnuPG.GnuPG"), choco("gnupg")),
  "https://gnupg.org", "Protect your private key and passphrase.", "pgp,encryption")

T("age", "age", "privacy", "Simple modern file encryption", "age",
  apt("age"), apt("age"), winget("FiloSottile.age"),
  "https://age-encryption.org", "Small and audited; keep identity files offline.", "encryption,cli")

T("openssl", "OpenSSL", "privacy", "TLS toolkit and certificate utility", "openssl",
  apt("openssl"), apt("openssl"), alt(winget("ShiningLight.OpenSSL"), choco("openssl")),
  "https://www.openssl.org", "Know the difference between 1.1 and 3.x configs.", "tls,crypto")

T("mat2", "MAT2", "privacy", "Metadata anonymisation toolkit", "mat2",
  apt("mat2"), apt("mat2"), pipx("mat2"),
  "https://0xacab.org/jvoisin/mat2", "Removes metadata from many file formats.", "metadata,privacy")

T("bleachbit", "BleachBit", "privacy", "System cleaner and privacy tool", "bleachbit",
  apt("bleachbit"), apt("bleachbit"), alt(winget("BleachBit.BleachBit"), choco("bleachbit")),
  "https://www.bleachbit.org", "Review every cleaner before running as root.", "cleanup,privacy")

T("onion-share", "OnionShare", "privacy", "Share files and host services over Tor", "onionshare",
  apt("onionshare"), apt("onionshare"), manual("https://onionshare.org/"),
  "https://onionshare.org", "Linux packages are official; use the installer on Windows. Keep the service running while the share is active.", "tor,share")

T("rclone", "rclone", "privacy", "Cloud storage sync and mount tool", "rclone",
  apt("rclone"), apt("rclone"), alt(winget("Rclone.Rclone"), choco("rclone")),
  "https://rclone.org", "Check remote encryption and sharing settings.", "cloud,sync")

T("syncthing", "Syncthing", "privacy", "Peer-to-peer file synchronization", "syncthing",
  apt("syncthing"), apt("syncthing"), alt(winget("Syncthing.Syncthing"), choco("syncthing")),
  "https://syncthing.net", "Web UI binds to localhost by default.", "sync,privacy")

T("nextcloud-desktop", "Nextcloud Desktop", "privacy", "Nextcloud file sync client", "nextcloud",
  apt("nextcloud-desktop"), apt("nextcloud-desktop"), alt(winget("Nextcloud.NextcloudDesktop"), choco("nextcloud-client")),
  "https://nextcloud.com", "Self-hosted or provider account required.", "cloud,sync")

T("awscli", "AWS CLI", "cloudsec", "Amazon Web Services command-line interface", "aws",
  snap("aws-cli", classic=True), apt("awscli"), alt(winget("Amazon.AWSCLI"), choco("awscli")),
  "https://aws.amazon.com/cli/", "Configure named profiles; avoid long-lived root keys.", "aws,cloud")

T("azure-cli", "Azure CLI", "cloudsec", "Microsoft Azure command-line interface", "az",
  manual("https://learn.microsoft.com/cli/azure/install-azure-cli-linux"), apt("azure-cli"),
  alt(winget("Microsoft.AzureCLI"), choco("azure-cli")),
  "https://learn.microsoft.com/cli/azure/", "Use service principals or managed identities.", "azure,cloud")

T("google-cloud-cli", "Google Cloud CLI", "cloudsec", "Google Cloud command-line interface", "gcloud",
  manual("https://cloud.google.com/sdk/docs/install"), manual("https://cloud.google.com/sdk/docs/install"),
  alt(winget("Google.CloudSDK"), choco("gcloudsdk")),
  "https://cloud.google.com/sdk", "Official apt repo on Linux; avoid personal credentials in shared shells.", "gcp,cloud")

T("trivy", "Trivy", "cloudsec", "Container, filesystem and IaC vulnerability scanner", "trivy",
  go("github.com/aquasecurity/trivy/cmd/trivy"), apt("trivy"), alt(winget("AquaSecurity.Trivy"), choco("trivy")),
  "https://trivy.dev", "Downloads its vulnerability database on first run.", "container,sca")

T("grype", "Grype", "cloudsec", "Vulnerability scanner for images and filesystems", "grype",
  go("github.com/anchore/grype/cmd/grype"), go("github.com/anchore/grype/cmd/grype"),
  alt(winget("Anchore.Grype"), choco("grype")),
  "https://github.com/anchore/grype", "Pairs well with syft SBOMs.", "container,sca")

T("syft", "Syft", "cloudsec", "Generates SBOMs for images and directories", "syft",
  go("github.com/anchore/syft/cmd/syft"), apt("syft"), alt(winget("Anchore.Syft"), choco("syft")),
  "https://github.com/anchore/syft", "Use before grype or trivy in CI.", "sbom,container")

T("cosign", "Cosign", "cloudsec", "Container signing and verification", "cosign",
  go("github.com/sigstore/cosign/v2/cmd/cosign"), apt("cosign"), alt(winget("sigstore.cosign"), choco("cosign")),
  "https://docs.sigstore.dev", "Keyless signing needs an OIDC identity.", "supply-chain,containers")

T("osv-scanner", "OSV-Scanner", "cloudsec", "Dependency vulnerability scanning via OSV", "osv-scanner",
  go("github.com/google/osv-scanner/v2/cmd/osv-scanner"), go("github.com/google/osv-scanner/v2/cmd/osv-scanner"),
  choco("osv-scanner"),
  "https://google.github.io/osv-scanner/", "Works on lockfiles, SBOMs and container images.", "sca,dependencies")

T("gitleaks", "Gitleaks", "cloudsec", "Finds secrets in git history", "gitleaks",
  go("github.com/gitleaks/gitleaks/v8"), apt("gitleaks"), alt(winget("gitleaks.gitleaks"), choco("gitleaks")),
  "https://github.com/gitleaks/gitleaks", "Use --redact when sharing logs.", "secrets,git")

T("trufflehog", "TruffleHog", "cloudsec", "Secret detection with live verification", "trufflehog",
  go("github.com/trufflesecurity/trufflehog/v3"), apt("trufflehog"),
  choco("trufflehog"),
  "https://github.com/trufflesecurity/trufflehog", "Verification makes network calls.", "secrets,git")

T("checkov", "Checkov", "cloudsec", "IaC misconfiguration scanner", "checkov",
  pipx("checkov"), pipx("checkov"), pipx("checkov"),
  "https://www.checkov.io", "Large Python tool; pipx keeps it isolated.", "iac,scan")

T("prowler", "Prowler", "cloudsec", "Multi-cloud security assessments", "prowler",
  pipx("prowler"), pipx("prowler"), pipx("prowler"),
  "https://prowler.com", "Needs read-only cloud credentials.", "cloud,audit")

T("scoutsuite", "ScoutSuite", "cloudsec", "Multi-cloud security auditing", "scoutsuite",
  pipx("scoutsuite"), pipx("scoutsuite"), pipx("scoutsuite"),
  "https://github.com/nccgroup/ScoutSuite", "Needs read-only credentials; reports may contain secrets.", "cloud,audit")

T("cloudsplaining", "Cloudsplaining", "cloudsec", "AWS IAM least-privilege risk assessment", "cloudsplaining",
  pipx("cloudsplaining"), pipx("cloudsplaining"), pipx("cloudsplaining"),
  "https://github.com/salesforce/cloudsplaining", "Requires AWS account data or credentials.", "aws,iam")

T("kube-bench", "kube-bench", "cloudsec", "CIS Kubernetes benchmark checks", "kube-bench",
  go("github.com/aquasecurity/kube-bench"), go("github.com/aquasecurity/kube-bench"),
  manual("https://github.com/aquasecurity/kube-bench/releases"),
  "https://github.com/aquasecurity/kube-bench", "Run inside the cluster or against node configs.", "kubernetes,cis")

T("kube-hunter", "kube-hunter", "cloudsec", "Kubernetes penetration testing tool", "kube-hunter",
  pipx("kube-hunter"), pipx("kube-hunter"), pipx("kube-hunter"),
  "https://github.com/aquasecurity/kube-hunter", "Active checks; authorized clusters only.", "kubernetes,pentest")

T("kubescape", "Kubescape", "cloudsec", "Kubernetes posture and compliance scanner", "kubescape",
  manual("https://github.com/kubescape/kubescape/releases"), manual("https://github.com/kubescape/kubescape/releases"),
  manual("https://github.com/kubescape/kubescape/releases"),
  "https://kubescape.io", "Install script or release bundle; review before running.", "kubernetes,posture")

T("pacu", "Pacu", "cloudsec", "AWS exploitation framework", "pacu",
  pipx("pacu"), apt("pacu"), pipx("pacu"),
  "https://github.com/RhinoSecurityLabs/pacu", "Authorized AWS accounts only.", "aws,exploit")

T("cloudfox", "CloudFox", "cloudsec", "Cloud enumeration for situational awareness", "cloudfox",
  go("github.com/BishopFox/cloudfox"), go("github.com/BishopFox/cloudfox"), go("github.com/BishopFox/cloudfox"),
  "https://github.com/BishopFox/cloudfox", "Read-only enumeration; respects cloud API limits.", "cloud,enum")

T("s3scanner", "S3Scanner", "cloudsec", "Find and inspect open S3 buckets", "s3scanner",
  pipx("s3scanner"), apt("s3scanner"), pipx("s3scanner"),
  "https://github.com/sa7mon/S3Scanner", "Only inspect buckets you are authorized to test.", "s3,cloud")

# ── mobile ───────────────────────────────────────────────────────────────────
T("adb", "Android Debug Bridge", "mobile", "Android device shell, install and debug", "adb",
  apt("adb"), apt("adb"), alt(winget("Google.PlatformTools"), choco("adb")),
  "https://developer.android.com/tools/adb", "Enable USB debugging on test devices only.", "android,device")

T("fastboot", "Fastboot", "mobile", "Android bootloader flashing utility", "fastboot",
  apt("fastboot"), apt("fastboot"), winget("Google.PlatformTools"),
  "https://developer.android.com/tools/fastboot", "Unlocking a bootloader wipes the device.", "android,bootloader")

T("scrcpy", "scrcpy", "mobile", "Display and control Android devices over USB or TCP", "scrcpy",
  apt("scrcpy"), apt("scrcpy"), alt(winget("Genymobile.scrcpy"), choco("scrcpy")),
  "https://github.com/Genymobile/scrcpy", "USB debugging must be enabled.", "android,remote")

T("mobsf", "MobSF", "mobile", "Mobile application security testing framework", "mobsf",
  manual("https://github.com/MobSF/Mobile-Security-Framework-MobSF"), manual("https://github.com/MobSF/Mobile-Security-Framework-MobSF"),
  manual("https://github.com/MobSF/Mobile-Security-Framework-MobSF"),
  "https://github.com/MobSF/Mobile-Security-Framework-MobSF", "Docker is the easiest install; upload only authorized apps.", "android,ios,scan")

T("androguard", "Androguard", "mobile", "Reverse engineering and analysis for Android apps", "androguard",
  apt("androguard"), apt("androguard"), pipx("androguard"),
  "https://github.com/androguard/androguard", "Python library and CLI tools.", "android,reverse")

T("apkid", "APKiD", "mobile", "Identifies Android packers, protectors and obfuscators", "apkid",
  pipx("apkid"), pipx("apkid"), pipx("apkid"),
  "https://github.com/rednaga/APKiD", "Good first pass before decompiling.", "android,malware")

T("apkleaks", "APKLeaks", "mobile", "Scan APKs for URLs, secrets and API keys", "apkleaks",
  pipx("apkleaks"), pipx("apkleaks"), pipx("apkleaks"),
  "https://github.com/dwisiswant0/apkleaks", "Requires jadx and aapt for best coverage.", "android,secrets")

T("quark-engine", "Quark-Engine", "mobile", "Android malware scoring and analysis", "quark",
  pipx("quark-engine"), apt("quark-engine"), pipx("quark-engine"),
  "https://github.com/quark-engine/quark-engine", "Rule set is included with the package.", "android,malware")

# ── hardware ─────────────────────────────────────────────────────────────────
T("hackrf", "HackRF", "hardware", "Software-defined radio transceiver tools", "hackrf_info",
  apt("hackrf"), apt("hackrf"), manual("https://github.com/greatscottgadgets/hackrf/releases"),
  "https://greatscottgadgets.com/hackrf/", "Windows needs Zadig USB drivers.", "sdr,rf")

T("rtl-sdr", "RTL-SDR", "hardware", "DVB-T dongle SDR tools", "rtl_test",
  apt("rtl-sdr"), apt("rtl-sdr"), manual("https://github.com/osmocom/rtl-sdr"),
  "https://osmocom.org/projects/rtl-sdr", "Windows drivers via Zadig.", "sdr,rf")

T("gqrx-sdr", "Gqrx", "hardware", "SDR receiver GUI", "gqrx",
  apt("gqrx-sdr"), apt("gqrx-sdr"), manual("https://gqrx.dk/download"),
  "https://gqrx.dk", "GUI; requires a supported SDR device.", "sdr,gui")

T("gnuradio", "GNU Radio", "hardware", "SDR signal processing framework", "gnuradio-companion",
  apt("gnuradio"), apt("gnuradio"), manual("https://wiki.gnuradio.org/index.php/InstallingGR"),
  "https://www.gnuradio.org", "Large install; use the official Windows installer.", "sdr,dsp")

T("urh", "Universal Radio Hacker", "hardware", "Investigate unknown wireless protocols", "urh",
  pipx("urh"), manual("https://github.com/jopohl/urh"), pipx("urh"),
  "https://github.com/jopohl/urh", "Needs an SDR or captured IQ data.", "sdr,protocol")

T("proxmark3", "Proxmark3", "hardware", "RFID/NFC research and cloning tool", "proxmark3",
  manual("https://github.com/RfidResearchGroup/proxmark3"), apt("proxmark3"), manual("https://github.com/RfidResearchGroup/proxmark3"),
  "https://github.com/RfidResearchGroup/proxmark3", "Build the client from source; hardware required.", "rfid,nfc")

T("mfoc", "Mifare Classic Offline Cracker", "hardware", "MIFARE Classic nested attack tool", "mfoc",
  apt("mfoc"), apt("mfoc"), manual("https://github.com/nfc-tools/mfoc"),
  "https://github.com/nfc-tools/mfoc", "Requires a compatible NFC reader.", "rfid,nfc")

T("libnfc-bin", "libnfc tools", "hardware", "Command-line NFC utilities", "nfc-list",
  apt("libnfc-bin"), apt("libnfc-bin"), manual("https://github.com/nfc-tools/libnfc"),
  "https://github.com/nfc-tools/libnfc", "Configure /etc/nfc/nfc.conf for your reader.", "nfc,rfid")

T("openocd", "OpenOCD", "hardware", "On-chip JTAG/SWD debugging and flashing", "openocd",
  apt("openocd"), apt("openocd"), choco("openocd"),
  "https://openocd.org", "Needs a supported probe and target config.", "jtag,embedded")

T("flashrom", "Flashrom", "hardware", "Read, write and verify flash chips", "flashrom",
  apt("flashrom"), apt("flashrom"), manual("https://www.flashrom.org"),
  "https://www.flashrom.org", "Back up the original firmware before writing.", "firmware,flash")

T("esptool", "esptool", "hardware", "ESP8266/ESP32 flashing and serial utility", "esptool.py",
  pipx("esptool"), pipx("esptool"), pipx("esptool"),
  "https://github.com/espressif/esptool", "Identify the chip and back up flash first.", "esp32,firmware")

T("pulseview", "PulseView", "hardware", "Logic analyzer GUI for sigrok", "pulseview",
  apt("pulseview"), apt("pulseview"), manual("https://sigrok.org/wiki/Downloads"),
  "https://sigrok.org", "Works with many cheap logic analyzers.", "logic,sigrok")

# ── phishing ─────────────────────────────────────────────────────────────────
T("set", "Social-Engineer Toolkit", "phishing", "Social engineering attack framework", "setoolkit",
  manual("https://github.com/trustedsec/social-engineer-toolkit"), apt("set"), manual("https://github.com/trustedsec/social-engineer-toolkit"),
  "https://github.com/trustedsec/social-engineer-toolkit", "Authorized awareness campaigns only.", "phishing,social")

T("gophish", "GoPhish", "phishing", "Phishing campaign management platform", "gophish",
  go("github.com/gophish/gophish"), apt("gophish"), go("github.com/gophish/gophish"),
  "https://getgophish.com", "Web UI; use a dedicated domain and written authorization.", "phishing,campaign")

T("evilginx2", "Evilginx2", "phishing", "Reverse-proxy phishing framework", "evilginx2",
  go("github.com/kgretzky/evilginx2"), apt("evilginx2"), go("github.com/kgretzky/evilginx2"),
  "https://github.com/kgretzky/evilginx2", "Highly sensitive; written authorization and logging required.", "phishing,proxy")

T("king-phisher", "King Phisher", "phishing", "Phishing simulation server", "king-phisher",
  manual("https://github.com/securestate/king-phisher"), manual("https://github.com/securestate/king-phisher"),
  manual("https://github.com/securestate/king-phisher"),
  "https://github.com/securestate/king-phisher", "Server plus client; test only your own users.", "phishing,simulation")

T("zphisher", "ZPhisher", "phishing", "Automated phishing page generator", "zphisher",
  manual("https://github.com/htr-tech/zphisher"), manual("https://github.com/htr-tech/zphisher"),
  manual("https://github.com/htr-tech/zphisher"),
  "https://github.com/htr-tech/zphisher", "Educational labs only; credential theft is illegal without consent.", "phishing,script")

T("httrack", "HTTrack", "phishing", "Copy websites for offline analysis", "httrack",
  apt("httrack"), apt("httrack"), choco("httrack"),
  "https://www.httrack.com", "Respect copyright and target permissions.", "web,copy")

# ── browsers ─────────────────────────────────────────────────────────────────
T("firefox", "Firefox", "browser", "Mozilla Firefox web browser", "firefox",
  snap("firefox"), apt("firefox-esr"), alt(winget("Mozilla.Firefox"), choco("firefox")),
  "https://www.mozilla.org/firefox/", "Ubuntu ships Firefox as a snap; Kali uses firefox-esr.", "browser")

T("chromium", "Chromium", "browser", "Open-source Chromium browser", "chromium",
  snap("chromium"), apt("chromium"), choco("chromium"),
  "https://www.chromium.org", "Ubuntu snap is maintained by Canonical.", "browser")

T("google-chrome", "Google Chrome", "browser", "Google Chrome stable browser", "google-chrome",
  manual("https://www.google.com/chrome/"), manual("https://www.google.com/chrome/"),
  alt(winget("Google.Chrome"), choco("googlechrome")),
  "https://www.google.com/chrome/", "Use the official .deb or repository; avoid third-party builds.", "browser")

T("brave", "Brave", "browser", "Privacy-focused Chromium browser", "brave-browser",
  manual("https://brave.com/linux/"), manual("https://brave.com/linux/"),
  alt(winget("Brave.Brave"), choco("brave")),
  "https://brave.com", "Add the official repository and signing key.", "browser,privacy")

T("microsoft-edge", "Microsoft Edge", "browser", "Microsoft Edge browser", "microsoft-edge",
  manual("https://www.microsoft.com/edge"), manual("https://www.microsoft.com/edge"),
  alt(winget("Microsoft.Edge"), choco("microsoft-edge")),
  "https://www.microsoft.com/edge", "Official .deb for Linux.", "browser")

T("vivaldi", "Vivaldi", "browser", "Customisable Chromium browser", "vivaldi",
  manual("https://vivaldi.com/download/"), manual("https://vivaldi.com/download/"),
  alt(winget("Vivaldi.Vivaldi"), choco("vivaldi")),
  "https://vivaldi.com", "Official .deb/.rpm; sync requires an account.", "browser")

# ── communication ────────────────────────────────────────────────────────────
T("discord", "Discord", "communication", "Voice, video and text chat", "discord",
  snap("discord"), manual("https://discord.com/download"), alt(winget("Discord.Discord"), choco("discord")),
  "https://discord.com", "Snap on Ubuntu; official .deb otherwise.", "chat,voice")

T("slack", "Slack", "communication", "Team messaging and calls", "slack",
  snap("slack"), manual("https://slack.com/downloads/linux"), alt(winget("SlackTechnologies.Slack"), choco("slack")),
  "https://slack.com", "Workspace account required.", "chat,team")

T("zoom", "Zoom", "communication", "Video conferencing client", "zoom",
  snap("zoom-client"), manual("https://zoom.us/download?os=linux"), alt(winget("Zoom.Zoom"), choco("zoom")),
  "https://zoom.us", "The snap is community-maintained; the official .deb is also available.", "video,meeting")

T("teams", "Microsoft Teams", "communication", "Microsoft Teams client", "teams",
  manual("https://www.microsoft.com/microsoft-teams/download-app"), manual("https://www.microsoft.com/microsoft-teams/download-app"),
  alt(winget("Microsoft.Teams"), choco("microsoft-teams")),
  "https://www.microsoft.com/microsoft-teams", "Linux client packaging changes often; check the official page.", "chat,meeting")

T("telegram", "Telegram Desktop", "communication", "Telegram messaging client", "telegram-desktop",
  snap("telegram-desktop"), apt("telegram-desktop"), alt(winget("Telegram.TelegramDesktop"), choco("telegram")),
  "https://telegram.org", "Official clients; verify the source of any third-party build.", "chat,messenger")

T("signal", "Signal Desktop", "communication", "End-to-end encrypted messenger", "signal-desktop",
  manual("https://signal.org/download/linux/"), manual("https://signal.org/download/linux/"),
  alt(winget("OpenWhisperSystems.Signal"), manual("https://signal.org/download/")),
  "https://signal.org", "Use the official repository and signing key.", "chat,encryption")

T("element", "Element", "communication", "Matrix chat client", "element-desktop",
  snap("element-desktop"), manual("https://element.io/download"), alt(winget("Element.Element"), manual("https://element.io/download")),
  "https://element.io", "Matrix account required; E2EE is per-room.", "chat,matrix")

T("thunderbird", "Thunderbird", "communication", "Mozilla mail and calendar client", "thunderbird",
  snap("thunderbird"), apt("thunderbird"), alt(winget("Mozilla.Thunderbird"), choco("thunderbird")),
  "https://www.thunderbird.net", "Ubuntu ships a snap; Kali uses the apt package.", "mail")

# ── development ──────────────────────────────────────────────────────────────
T("vscode", "VS Code", "development", "Visual Studio Code editor", "code",
  snap("code", classic=True), manual("https://code.visualstudio.com/docs/setup/linux"),
  alt(winget("Microsoft.VisualStudioCode"), choco("vscode")),
  "https://code.visualstudio.com", "Microsoft repository on Kali/Debian; snap on Ubuntu.", "editor,ide")

T("neovim", "Neovim", "development", "Modern Vim-based editor", "nvim",
  apt("neovim"), apt("neovim"), alt(winget("Neovim.Neovim"), choco("neovim")),
  "https://neovim.io", "Bring your own config.", "editor")

T("vim", "Vim", "development", "Classic modal text editor", "vim",
  apt("vim"), apt("vim"), alt(winget("vim.vim"), choco("vim")),
  "https://www.vim.org", "The base install is minimal; add plugins as needed.", "editor")

T("emacs", "GNU Emacs", "development", "Extensible text editor and environment", "emacs",
  apt("emacs"), apt("emacs"), alt(winget("GNU.Emacs"), choco("emacs")),
  "https://www.gnu.org/software/emacs/", "Use a starter kit if you are new.", "editor")

T("jetbrains-toolbox", "JetBrains Toolbox", "development", "Manage JetBrains IDEs", "jetbrains-toolbox",
  manual("https://www.jetbrains.com/toolbox-app/"), manual("https://www.jetbrains.com/toolbox-app/"),
  alt(winget("JetBrains.Toolbox"), choco("jetbrains-toolbox")),
  "https://www.jetbrains.com/toolbox-app/", "Installs IDEs into the user account.", "ide")

T("postman", "Postman", "development", "API development and testing client", "postman",
  snap("postman"), manual("https://www.postman.com/downloads/"), alt(winget("Postman.Postman"), choco("postman")),
  "https://www.postman.com", "Account required for sync.", "api,http")

T("git", "Git", "development", "Distributed version control", "git",
  apt("git"), apt("git"), alt(winget("Git.Git"), choco("git")),
  "https://git-scm.com", "Configure user.name, user.email and a signing key.", "vcs")

T("gh", "GitHub CLI", "development", "GitHub from the command line", "gh",
  apt("gh"), manual("https://github.com/cli/cli/blob/trunk/docs/install_linux.md"), alt(winget("GitHub.cli"), choco("gh")),
  "https://cli.github.com", "Run gh auth login after install.", "git,github")

T("glab", "GitLab CLI", "development", "GitLab from the command line", "glab",
  apt("glab"), apt("glab"), alt(winget("GLab.GLab"), choco("glab")),
  "https://gitlab.com/gitlab-org/cli", "Run glab auth login after install.", "git,gitlab")

T("lazygit", "lazygit", "development", "Terminal UI for git", "lazygit",
  go("github.com/jesseduffield/lazygit"), apt("lazygit"), alt(winget("JesseDuffield.lazygit"), choco("lazygit")),
  "https://github.com/jesseduffield/lazygit", "Fast commit and branch workflow.", "git,tui")

T("make", "GNU Make", "development", "Build automation tool", "make",
  apt("make"), apt("make"), choco("make"),
  "https://www.gnu.org/software/make/", "On Windows use MSYS2 or WSL for a full toolchain.", "build")

T("cmake", "CMake", "development", "Cross-platform build system generator", "cmake",
  apt("cmake"), apt("cmake"), alt(winget("Kitware.CMake"), choco("cmake")),
  "https://cmake.org", "Pair with Ninja for faster builds.", "build")

T("gcc", "GCC", "development", "GNU Compiler Collection", "gcc",
  apt("gcc"), apt("gcc"), manual("https://gcc.gnu.org/install/"),
  "https://gcc.gnu.org", "Install build-essential for headers and make.", "compiler")

T("clang", "Clang", "development", "LLVM C/C++ compiler", "clang",
  apt("clang"), apt("clang"), alt(winget("LLVM.LLVM"), choco("llvm")),
  "https://clang.llvm.org", "Pair with lldb for debugging.", "compiler")

T("go", "Go", "development", "Go toolchain", "go",
  apt("golang-go"), apt("golang-go"), alt(winget("GoLang.Go"), choco("golang")),
  "https://go.dev", "Add ~/go/bin to PATH for go install tools.", "language")

T("nodejs", "Node.js", "development", "JavaScript runtime and npm", "node",
  apt("nodejs"), apt("nodejs"), alt(winget("OpenJS.NodeJS.LTS"), choco("nodejs-lts")),
  "https://nodejs.org", "Use nvm or fnm if you need multiple versions.", "language,javascript")

T("python", "Python", "development", "Python 3 interpreter and pip", "python3",
  apt("python3"), apt("python3"), alt(winget("Python.Python.3.12"), choco("python")),
  "https://www.python.org", "Use a virtualenv per project; avoid sudo pip.", "language")

T("java", "OpenJDK", "development", "Java Development Kit", "java",
  apt("default-jdk"), apt("default-jdk"), alt(winget("EclipseAdoptium.Temurin.21.JDK"), choco("temurin")),
  "https://adoptium.net", "Install Temurin or the distro JDK; match the target version.", "language,java")

T("rust", "Rust", "development", "Rust compiler and Cargo", "rustc",
  apt("rustc"), apt("rustc"), alt(winget("Rustlang.Rustup"), choco("rust")),
  "https://www.rust-lang.org", "rustup is the recommended installer; apt lags releases.", "language")

T("uv", "uv", "development", "Fast Python package and project manager", "uv",
  manual("https://docs.astral.sh/uv/getting-started/installation/"), manual("https://docs.astral.sh/uv/getting-started/installation/"),
  alt(winget("astral-sh.uv"), manual("https://docs.astral.sh/uv/getting-started/installation/")),
  "https://docs.astral.sh/uv/", "Official installer or pipx; replaces pip/pip-tools workflows.", "python,package")

T("poetry", "Poetry", "development", "Python dependency and packaging manager", "poetry",
  pipx("poetry"), pipx("poetry"), pipx("poetry"),
  "https://python-poetry.org", "pipx keeps Poetry isolated from project environments.", "python,package")

T("pnpm", "pnpm", "development", "Fast, disk-efficient npm-compatible package manager", "pnpm",
  npm("pnpm"), npm("pnpm"), alt(winget("pnpm.pnpm"), choco("pnpm")),
  "https://pnpm.io", "Requires Node.js.", "javascript,package")

T("yarn", "Yarn", "development", "JavaScript package manager", "yarn",
  npm("yarn"), npm("yarn"), alt(winget("Yarn.Yarn"), choco("yarn")),
  "https://yarnpkg.com", "Use Corepack on modern Node if possible.", "javascript,package")

T("bun", "Bun", "development", "JavaScript runtime and package manager", "bun",
  manual("https://bun.sh/docs/installation"), manual("https://bun.sh/docs/installation"),
  alt(winget("Oven-sh.Bun"), manual("https://bun.sh/docs/installation")),
  "https://bun.sh", "Fast but younger ecosystem; test compatibility.", "javascript,runtime")

T("deno", "Deno", "development", "Secure JavaScript and TypeScript runtime", "deno",
  manual("https://docs.deno.com/runtime/getting_started/installation/"), manual("https://docs.deno.com/runtime/getting_started/installation/"),
  alt(winget("DenoLand.Deno"), manual("https://docs.deno.com/runtime/getting_started/installation/")),
  "https://deno.com", "Permissions are deny-by-default.", "javascript,runtime")

T("jq", "jq", "development", "Command-line JSON processor", "jq",
  apt("jq"), apt("jq"), alt(winget("jqlang.jq"), choco("jq")),
  "https://jqlang.github.io/jq/", "Essential for API work and logs.", "json,cli")

T("yq", "yq", "development", "Command-line YAML and JSON processor", "yq",
  apt("yq"), apt("yq"), alt(winget("MikeFarah.yq"), choco("yq")),
  "https://github.com/mikefarah/yq", "There are two yq projects; this is the Go version.", "yaml,cli")

T("httpie", "HTTPie", "development", "Human-friendly HTTP client", "http",
  apt("httpie"), apt("httpie"), alt(winget("HTTPie.HTTPie"), choco("httpie")),
  "https://httpie.io", "Nicer than curl for manual API testing.", "http,api")

T("shellcheck", "ShellCheck", "development", "Static analysis for shell scripts", "shellcheck",
  apt("shellcheck"), apt("shellcheck"), alt(winget("Koalaman.ShellCheck"), choco("shellcheck")),
  "https://www.shellcheck.net", "Run it in CI for every shell script.", "lint,shell")

T("android-studio", "Android Studio", "development", "Android IDE and SDK manager", "android-studio",
  snap("android-studio", classic=True), manual("https://developer.android.com/studio"),
  alt(winget("Google.AndroidStudio"), choco("androidstudio")),
  "https://developer.android.com/studio", "Large install; includes adb and emulator tooling.", "android,ide")

T("terraform", "Terraform", "development", "Infrastructure as code CLI", "terraform",
  snap("terraform", classic=True), apt("terraform"), alt(winget("Hashicorp.Terraform"), choco("terraform")),
  "https://www.terraform.io", "Use remote state and lock files.", "iac,cloud")

T("ansible", "Ansible", "development", "Agentless configuration management", "ansible",
  apt("ansible"), apt("ansible"), pipx("ansible"),
  "https://www.ansible.com", "Use collections and a vault for secrets.", "automation,config")

T("kustomize", "Kustomize", "development", "Kubernetes manifest customisation", "kustomize",
  go("sigs.k8s.io/kustomize/kustomize/v5"), apt("kustomize"), choco("kustomize"),
  "https://kustomize.io", "Built into kubectl -k on modern versions.", "kubernetes,iac")

# ── terminal ─────────────────────────────────────────────────────────────────
T("windows-terminal", "Windows Terminal", "terminal", "Modern Windows terminal", "wt",
  manual("https://github.com/microsoft/terminal"), manual("https://github.com/microsoft/terminal"),
  alt(winget("Microsoft.WindowsTerminal"), choco("microsoft-windows-terminal")),
  "https://github.com/microsoft/terminal", "Windows-only; already present on Windows 11.", "windows,terminal")

T("powershell", "PowerShell", "terminal", "Cross-platform PowerShell", "pwsh",
  manual("https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-linux"), apt("powershell"),
  alt(winget("Microsoft.PowerShell"), choco("powershell")),
  "https://microsoft.com/powershell", "Kali ships it; Ubuntu uses the Microsoft repository.", "shell,windows")

T("oh-my-posh", "Oh My Posh", "terminal", "Prompt theme engine", "oh-my-posh",
  manual("https://ohmyposh.dev/docs/installation/linux"), manual("https://ohmyposh.dev/docs/installation/linux"),
  alt(winget("JanDeDobbeleer.OhMyPosh"), choco("oh-my-posh")),
  "https://ohmyposh.dev", "Works with bash, zsh, fish and PowerShell.", "prompt,shell")

T("starship", "Starship", "terminal", "Fast cross-shell prompt", "starship",
  manual("https://starship.rs/guide/#%F0%9F%9A%80-installation"), apt("starship"),
  alt(winget("Starship.Starship"), choco("starship")),
  "https://starship.rs", "Add the init line to your shell config.", "prompt,shell")

T("zsh", "Zsh", "terminal", "Z shell", "zsh",
  apt("zsh"), apt("zsh"), manual("https://zsh.sourceforge.io"),
  "https://zsh.sourceforge.io", "Change your shell with chsh -s $(command -v zsh).", "shell")

T("fish", "Fish", "terminal", "Friendly interactive shell", "fish",
  apt("fish"), apt("fish"), "-",
  "https://fishshell.com", "No native Windows build; use WSL. Syntax differs from POSIX sh; check scripts.", "shell")

T("tmux", "tmux", "terminal", "Terminal multiplexer", "tmux",
  apt("tmux"), apt("tmux"), manual("https://github.com/tmux/tmux"),
  "https://github.com/tmux/tmux", "Use a config and a plugin manager.", "terminal,session")

T("fzf", "fzf", "terminal", "Fuzzy finder for the command line", "fzf",
  apt("fzf"), apt("fzf"), alt(winget("junegunn.fzf"), choco("fzf")),
  "https://github.com/junegunn/fzf", "Ubuntu 24.04 ships an older fzf; install upstream for new flags.", "search,cli")

T("ripgrep", "ripgrep", "terminal", "Fast recursive grep", "rg",
  apt("ripgrep"), apt("ripgrep"), alt(winget("BurntSushi.ripgrep.MSVC"), choco("ripgrep")),
  "https://github.com/BurntSushi/ripgrep", "Respects .gitignore by default.", "search,cli")

T("fd", "fd", "terminal", "Fast find alternative", "fd",
  apt("fd-find"), apt("fd-find"), alt(winget("sharkdp.fd"), choco("fd")),
  "https://github.com/sharkdp/fd", "The Ubuntu binary is fdfind; symlink or alias fd.", "search,cli")

T("bat", "bat", "terminal", "cat clone with syntax highlighting", "bat",
  apt("bat"), apt("bat"), alt(winget("sharkdp.bat"), choco("bat")),
  "https://github.com/sharkdp/bat", "The Ubuntu binary may be batcat; alias it.", "view,cli")

T("eza", "eza", "terminal", "Modern ls replacement", "eza",
  apt("eza"), apt("eza"), alt(winget("eza-community.eza"), choco("eza")),
  "https://github.com/eza-community/eza", "Often aliased over ls.", "files,cli")

T("zoxide", "zoxide", "terminal", "Smarter cd command", "zoxide",
  apt("zoxide"), apt("zoxide"), alt(winget("ajeetdsouza.zoxide"), choco("zoxide")),
  "https://github.com/ajeetdsouza/zoxide", "Add the shell init hook.", "navigation,cli")

T("btop", "btop", "terminal", "Resource monitor with a rich TUI", "btop",
  apt("btop"), apt("btop"), winget("aristocratos.btop4win"),
  "https://github.com/aristocratos/btop", "Needs a terminal with good Unicode support.", "monitor,cli")

T("fastfetch", "fastfetch", "terminal", "Fast system information fetch", "fastfetch",
  manual("https://github.com/fastfetch-cli/fastfetch/wiki/Installation"), apt("fastfetch"),
  alt(winget("fastfetch-cli.fastfetch"), choco("fastfetch")),
  "https://github.com/fastfetch-cli/fastfetch", "Ubuntu 24.04 may lack a package; use the release binary.", "fetch,cli")

# ── containers ───────────────────────────────────────────────────────────────
T("docker", "Docker", "container", "Container engine and CLI", "docker",
  apt("docker.io"), apt("docker.io"), alt(winget("Docker.DockerDesktop"), choco("docker-desktop")),
  "https://www.docker.com", "Add your user to the docker group only if you accept root-equivalent access.", "container")

T("docker-compose", "Docker Compose", "container", "Define and run multi-container apps", "docker-compose",
  apt("docker-compose-v2"), apt("docker-compose"), alt(winget("Docker.DockerCompose"), choco("docker-compose")),
  "https://docs.docker.com/compose/", "Compose v2 is invoked as docker compose.", "container")

T("podman", "Podman", "container", "Daemonless container engine", "podman",
  apt("podman"), apt("podman"), alt(winget("RedHat.Podman"), choco("podman")),
  "https://podman.io", "Rootless by default; alias docker=podman if desired.", "container")

T("buildah", "Buildah", "container", "Build OCI images without a daemon", "buildah",
  apt("buildah"), apt("buildah"), manual("https://github.com/containers/buildah"),
  "https://buildah.io", "Great for rootless image builds.", "container,build")

T("skopeo", "Skopeo", "container", "Inspect and copy container images", "skopeo",
  apt("skopeo"), apt("skopeo"), manual("https://github.com/containers/skopeo"),
  "https://github.com/containers/skopeo", "Copy images between registries without a daemon.", "container,registry")

T("dive", "dive", "container", "Inspect Docker image layers", "dive",
  go("github.com/wagoodman/dive"), go("github.com/wagoodman/dive"), choco("dive"),
  "https://github.com/wagoodman/dive", "Useful for reducing image size.", "container,image")

T("lazydocker", "lazydocker", "container", "Terminal UI for Docker and Compose", "lazydocker",
  go("github.com/jesseduffield/lazydocker"), go("github.com/jesseduffield/lazydocker"), choco("lazydocker"),
  "https://github.com/jesseduffield/lazydocker", "TUI wrapper around the Docker API.", "container,tui")

T("kubectl", "kubectl", "container", "Kubernetes control-plane CLI", "kubectl",
  snap("kubectl", classic=True), apt("kubectl"), alt(winget("Kubernetes.kubectl"), choco("kubernetes-cli")),
  "https://kubernetes.io/docs/reference/kubectl/", "Match the client version to the cluster.", "kubernetes")

T("helm", "Helm", "container", "Kubernetes package manager", "helm",
  snap("helm", classic=True), go("helm.sh/helm/v3/cmd/helm"), alt(winget("Helm.Helm"), choco("helm")),
  "https://helm.sh", "Review chart values before installing into a cluster.", "kubernetes,package")

T("k9s", "k9s", "container", "Terminal UI for Kubernetes", "k9s",
  go("github.com/derailed/k9s"), go("github.com/derailed/k9s"), choco("k9s"),
  "https://k9scli.io", "Fast cluster navigation; read-only mode is available.", "kubernetes,tui")

T("minikube", "minikube", "container", "Local single-node Kubernetes", "minikube",
  manual("https://minikube.sigs.k8s.io/docs/start/"), manual("https://minikube.sigs.k8s.io/docs/start/"),
  alt(winget("Kubernetes.minikube"), choco("minikube")),
  "https://minikube.sigs.k8s.io", "Needs a driver such as Docker or KVM.", "kubernetes,local")

T("kind", "kind", "container", "Kubernetes in Docker", "kind",
  go("sigs.k8s.io/kind"), apt("kind"), alt(winget("Kubernetes.kind"), go("sigs.k8s.io/kind")),
  "https://kind.sigs.k8s.io", "Good for CI and disposable clusters.", "kubernetes,local")

# ── databases ────────────────────────────────────────────────────────────────
T("postgresql", "PostgreSQL", "database", "Relational database server", "psql",
  apt("postgresql"), apt("postgresql"), alt(winget("PostgreSQL.PostgreSQL.16"), choco("postgresql")),
  "https://www.postgresql.org", "Set a strong password and listen address.", "sql,database")

T("mysql", "MySQL", "database", "MySQL database server", "mysql",
  apt("mysql-server"), apt("default-mysql-server"), alt(winget("Oracle.MySQL"), choco("mysql")),
  "https://www.mysql.com", "Run mysql_secure_installation after setup.", "sql,database")

T("mariadb", "MariaDB", "database", "MariaDB database server", "mariadb",
  apt("mariadb-server"), apt("mariadb-server"), alt(winget("MariaDB.Server"), choco("mariadb")),
  "https://mariadb.org", "Drop-in MySQL replacement.", "sql,database")

T("sqlite", "SQLite", "database", "Embedded SQL database engine", "sqlite3",
  apt("sqlite3"), apt("sqlite3"), alt(winget("SQLite.SQLite"), choco("sqlite")),
  "https://sqlite.org", "Single-file database; back up the file and WAL.", "sql,database")

T("mongodb", "MongoDB", "database", "Document database server", "mongod",
  manual("https://www.mongodb.com/docs/manual/administration/install-on-linux/"), manual("https://www.mongodb.com/docs/manual/administration/install-on-linux/"),
  alt(winget("MongoDB.Server"), choco("mongodb")),
  "https://www.mongodb.com", "Official repository; enable auth before exposing it.", "nosql,database")

T("redis", "Redis", "database", "In-memory key-value store", "redis-server",
  apt("redis-server"), apt("redis-server"), choco("redis-64"),
  "https://redis.io", "Bind to localhost and require a password.", "kv,database")

T("memcached", "Memcached", "database", "Distributed memory cache", "memcached",
  apt("memcached"), apt("memcached"), manual("https://memcached.org"),
  "https://memcached.org", "Never expose it to the public Internet.", "cache")

T("dbeaver", "DBeaver", "database", "Universal SQL client", "dbeaver",
  manual("https://dbeaver.io/download/"), apt("dbeaver"), alt(winget("DBeaver.DBeaver"), choco("dbeaver")),
  "https://dbeaver.io", "Community edition is free; drivers download on demand.", "sql,gui")

T("pgadmin", "pgAdmin", "database", "PostgreSQL administration GUI", "pgadmin4",
  manual("https://www.pgadmin.org/download/"), manual("https://www.pgadmin.org/download/"),
  alt(winget("PostgreSQL.pgAdmin"), choco("pgadmin4")),
  "https://www.pgadmin.org", "Web or desktop mode; put it behind TLS.", "postgres,gui")

T("mongodb-compass", "MongoDB Compass", "database", "MongoDB GUI", "mongodb-compass",
  manual("https://www.mongodb.com/products/compass"), manual("https://www.mongodb.com/products/compass"),
  alt(winget("MongoDB.Compass.Full"), choco("mongodb-compass")),
  "https://www.mongodb.com/products/compass", "Official GUI; use read-only credentials when possible.", "nosql,gui")

# ── media ────────────────────────────────────────────────────────────────────
T("vlc", "VLC", "media", "Media player for almost every format", "vlc",
  apt("vlc"), apt("vlc"), alt(winget("VideoLAN.VLC"), choco("vlc")),
  "https://www.videolan.org/vlc/", "Ubuntu may prefer the snap for codec updates.", "player")

T("mpv", "mpv", "media", "Minimal powerful media player", "mpv",
  apt("mpv"), apt("mpv"), alt(winget("mpv.net"), choco("mpv")),
  "https://mpv.io", "Scriptable and keyboard-driven.", "player")

T("obs-studio", "OBS Studio", "media", "Streaming and screen recording", "obs",
  apt("obs-studio"), apt("obs-studio"), alt(winget("OBSProject.OBSStudio"), choco("obs-studio")),
  "https://obsproject.com", "Check GPU encoder support.", "record,stream")

T("audacity", "Audacity", "media", "Audio editor and recorder", "audacity",
  apt("audacity"), apt("audacity"), alt(winget("Audacity.Audacity"), choco("audacity")),
  "https://www.audacityteam.org", "Keep project backups.", "audio")

T("gimp", "GIMP", "media", "Raster image editor", "gimp",
  apt("gimp"), apt("gimp"), alt(winget("GIMP.GIMP"), choco("gimp")),
  "https://www.gimp.org", "Large install; plugins are separate.", "image")

T("inkscape", "Inkscape", "media", "Vector graphics editor", "inkscape",
  apt("inkscape"), apt("inkscape"), alt(winget("Inkscape.Inkscape"), choco("inkscape")),
  "https://inkscape.org", "SVG-first workflow.", "vector")

T("krita", "Krita", "media", "Digital painting and illustration", "krita",
  apt("krita"), apt("krita"), alt(winget("KDE.Krita"), choco("krita")),
  "https://krita.org", "Tablet support is much better on Linux.", "paint")

T("blender", "Blender", "media", "3D creation suite", "blender",
  apt("blender"), apt("blender"), alt(winget("BlenderFoundation.Blender"), choco("blender")),
  "https://www.blender.org", "GPU rendering needs vendor drivers.", "3d")

T("kdenlive", "Kdenlive", "media", "Non-linear video editor", "kdenlive",
  apt("kdenlive"), apt("kdenlive"), alt(winget("KDE.Kdenlive"), choco("kdenlive")),
  "https://kdenlive.org", "Proxy clips help on weaker hardware.", "video")

T("ffmpeg", "FFmpeg", "media", "Audio and video conversion toolkit", "ffmpeg",
  apt("ffmpeg"), apt("ffmpeg"), alt(winget("Gyan.FFmpeg"), choco("ffmpeg")),
  "https://ffmpeg.org", "Learn the filter graph syntax; it is worth it.", "video,audio")

T("imagemagick", "ImageMagick", "media", "Image conversion and manipulation", "magick",
  apt("imagemagick"), apt("imagemagick"), alt(winget("ImageMagick.ImageMagick"), choco("imagemagick")),
  "https://imagemagick.org", "Policy files may restrict PDF and other formats.", "image,cli")

T("yt-dlp", "yt-dlp", "media", "Download videos from many sites", "yt-dlp",
  apt("yt-dlp"), apt("yt-dlp"), alt(winget("yt-dlp.yt-dlp"), choco("yt-dlp")),
  "https://github.com/yt-dlp/yt-dlp", "Respect site terms and copyright.", "download,video")

# ── office ───────────────────────────────────────────────────────────────────
T("libreoffice", "LibreOffice", "office", "Office suite", "libreoffice",
  apt("libreoffice"), apt("libreoffice"), alt(winget("TheDocumentFoundation.LibreOffice"), choco("libreoffice")),
  "https://www.libreoffice.org", "Large install; fonts are separate.", "office")

T("onlyoffice", "ONLYOFFICE", "office", "Office suite with Microsoft format support", "onlyoffice-desktopeditors",
  snap("onlyoffice-desktopeditors"), manual("https://www.onlyoffice.com/download-desktop.aspx"),
  alt(winget("ONLYOFFICE.DesktopEditors"), choco("onlyoffice")),
  "https://www.onlyoffice.com", "Check compatibility before relying on it for complex documents.", "office")

T("obsidian", "Obsidian", "office", "Markdown knowledge base", "obsidian",
  snap("obsidian"), apt("obsidian"), alt(winget("Obsidian.Obsidian"), choco("obsidian")),
  "https://obsidian.md", "Vaults are local Markdown; back them up.", "notes,markdown")

T("joplin", "Joplin", "office", "Encrypted note-taking and to-do app", "joplin",
  snap("joplin"), apt("joplin"), alt(winget("Joplin.Joplin"), choco("joplin")),
  "https://joplinapp.org", "Enable sync and encryption together.", "notes")

T("logseq", "Logseq", "office", "Local-first outliner and knowledge base", "logseq",
  manual("https://github.com/logseq/logseq/releases"), manual("https://github.com/logseq/logseq/releases"),
  alt(winget("Logseq.Logseq"), choco("logseq")),
  "https://logseq.com", "Markdown or org-mode files; keep backups.", "notes")

T("zotero", "Zotero", "office", "Reference and citation manager", "zotero",
  manual("https://www.zotero.org/download/"), manual("https://www.zotero.org/download/"),
  alt(winget("DigitalScholar.Zotero"), choco("zotero")),
  "https://www.zotero.org", "Use a library backup and a WebDAV target for PDFs.", "research")

T("calibre", "Calibre", "office", "E-book library and converter", "calibre",
  apt("calibre"), apt("calibre"), alt(winget("calibre.calibre"), choco("calibre")),
  "https://calibre-ebook.com", "Large Qt install.", "ebook")

T("okular", "Okular", "office", "Document viewer with annotation", "okular",
  apt("okular"), apt("okular"), manual("https://okular.kde.org"),
  "https://okular.kde.org", "Good PDF annotation on Linux.", "pdf")

T("xournalpp", "Xournal++", "office", "Handwriting and PDF annotation", "xournalpp",
  apt("xournalpp"), apt("xournalpp"), alt(winget("Xournal++.Xournal++"), choco("xournalpp")),
  "https://xournalpp.github.io", "Pressure-sensitive with supported tablets.", "pdf,notes")

T("drawio", "draw.io", "office", "Diagramming desktop app", "drawio",
  snap("drawio"), manual("https://www.drawio.com/"), alt(winget("JGraph.Draw"), choco("drawio")),
  "https://www.drawio.com", "Desktop build; the web app is also available.", "diagram")

# ── utilities ────────────────────────────────────────────────────────────────
T("7zip", "7-Zip", "utility", "Archive manager for 7z, zip and more", "7z",
  apt("7zip"), apt("7zip"), alt(winget("7zip.7zip"), choco("7zip")),
  "https://www.7-zip.org", "p7zip is unmaintained upstream but still packaged.", "archive")

T("unrar", "UnRAR", "utility", "Extract RAR archives", "unrar",
  apt("unrar"), apt("unrar"), choco("unrar"),
  "https://www.rarlab.com/rar_add.htm", "Non-free component on some distributions.", "archive")

T("timeshift", "Timeshift", "utility", "System snapshot and restore tool", "timeshift",
  apt("timeshift"), apt("timeshift"), manual("https://github.com/linuxmint/timeshift"),
  "https://github.com/linuxmint/timeshift", "Keep snapshots on a separate disk if possible.", "backup,linux")

T("gparted", "GParted", "utility", "Partition editor", "gparted",
  apt("gparted"), apt("gparted"), manual("https://gparted.org"),
  "https://gparted.org", "Back up data before changing partitions.", "disk,partition")

T("ncdu", "ncdu", "utility", "Disk usage analyzer", "ncdu",
  apt("ncdu"), apt("ncdu"), manual("https://dev.yorhel.nl/ncdu"),
  "https://dev.yorhel.nl/ncdu", "Fast way to find large directories.", "disk")

T("tree", "tree", "utility", "Recursive directory listing", "tree",
  apt("tree"), apt("tree"), choco("tree"),
  "https://oldmanprogrammer.net/source.php?dir=projects/tree", "Use -L to limit depth on huge trees.", "files")

T("duf", "duf", "utility", "Disk usage and free space viewer", "duf",
  apt("duf"), apt("duf"), choco("duf"),
  "https://github.com/muesli/duf", "Nicer output than df.", "disk")

T("lsof", "lsof", "utility", "List open files and sockets", "lsof",
  apt("lsof"), apt("lsof"), manual("https://github.com/lsof-org/lsof"),
  "https://github.com/lsof-org/lsof", "Useful for finding what holds a port or file.", "process,network")

T("rsync", "rsync", "utility", "Fast incremental file transfer", "rsync",
  apt("rsync"), apt("rsync"), choco("rsync"),
  "https://rsync.samba.org", "Use --dry-run before destructive syncs.", "sync,backup")

T("remmina", "Remmina", "utility", "Remote desktop client", "remmina",
  apt("remmina"), apt("remmina"), "-",
  "https://remmina.org", "Linux-only; use Windows App or mRemoteNG on Windows. Supports RDP, VNC and SSH.", "remote")

T("anydesk", "AnyDesk", "utility", "Remote desktop client", "anydesk",
  manual("https://anydesk.com/en/downloads/linux"), manual("https://anydesk.com/en/downloads/linux"),
  alt(winget("AnyDesk.AnyDesk"), choco("anydesk")),
  "https://anydesk.com", "Commercial; check licensing.", "remote")

T("rustdesk", "RustDesk", "utility", "Open-source remote desktop", "rustdesk",
  manual("https://rustdesk.com/download"), manual("https://rustdesk.com/download"),
  choco("rustdesk"),
  "https://rustdesk.com", "Self-host the relay for full control.", "remote,oss")

T("teamviewer", "TeamViewer", "utility", "Remote support client", "teamviewer",
  manual("https://www.teamviewer.com/en/download/linux/"), manual("https://www.teamviewer.com/en/download/linux/"),
  alt(winget("TeamViewer.TeamViewer"), choco("teamviewer")),
  "https://www.teamviewer.com", "Commercial; do not use free tier commercially.", "remote")

T("ventoy", "Ventoy", "utility", "Bootable USB creator", "ventoy",
  manual("https://www.ventoy.net/en/download.html"), manual("https://www.ventoy.net/en/download.html"),
  alt(winget("Ventoy.Ventoy"), choco("ventoy")),
  "https://www.ventoy.net", "Official Windows app and Linux tarball.", "usb,boot")

T("balena-etcher", "balenaEtcher", "utility", "Flash OS images to USB drives", "balena-etcher",
  manual("https://etcher.balena.io/"), manual("https://etcher.balena.io/"),
  winget("Balena.Etcher"),
  "https://etcher.balena.io", "Verify the download before writing.", "usb,image")

# ── virtualization ───────────────────────────────────────────────────────────
T("virtualbox", "VirtualBox", "virtualization", "Desktop hypervisor", "virtualbox",
  apt("virtualbox"), apt("virtualbox"), alt(winget("Oracle.VirtualBox"), choco("virtualbox")),
  "https://www.virtualbox.org", "Install the matching Extension Pack for USB and RDP.", "vm,hypervisor")

T("qemu", "QEMU", "virtualization", "Emulator and virtual machine monitor", "qemu-system-x86_64",
  apt("qemu-system-x86"), apt("qemu-system-x86"), manual("https://www.qemu.org/download/"),
  "https://www.qemu.org", "Pair with KVM on Linux for near-native speed.", "vm,emulation")

T("virt-manager", "virt-manager", "virtualization", "Libvirt VM management GUI", "virt-manager",
  apt("virt-manager"), apt("virt-manager"), manual("https://virt-manager.org"),
  "https://virt-manager.org", "Needs libvirtd and your user in the libvirt group.", "vm,libvirt")

T("vagrant", "Vagrant", "virtualization", "Reproducible development environments", "vagrant",
  manual("https://developer.hashicorp.com/vagrant/install"), manual("https://developer.hashicorp.com/vagrant/install"),
  alt(winget("Hashicorp.Vagrant"), choco("vagrant")),
  "https://www.vagrantup.com", "Pair with VirtualBox, libvirt or VMware.", "devops,vm")

T("packer", "Packer", "virtualization", "Machine image builder", "packer",
  manual("https://developer.hashicorp.com/packer/install"), manual("https://developer.hashicorp.com/packer/install"),
  alt(winget("Hashicorp.Packer"), choco("packer")),
  "https://www.packer.io", "Build images from version-controlled templates.", "devops,image")

T("multipass", "Multipass", "virtualization", "Ubuntu VM manager", "multipass",
  snap("multipass", classic=True), manual("https://multipass.run/install"),
  alt(winget("Canonical.Multipass"), manual("https://multipass.run/install")),
  "https://multipass.run", "Fast Ubuntu VMs; snap on Linux.", "vm,ubuntu")

# ── gaming ───────────────────────────────────────────────────────────────────
T("steam", "Steam", "gaming", "Game store and client", "steam",
  apt("steam-installer"), apt("steam-installer"), alt(winget("Valve.Steam"), choco("steam")),
  "https://store.steampowered.com", "Linux uses Proton for many Windows titles.", "games")

T("lutris", "Lutris", "gaming", "Game launcher for many stores and emulators", "lutris",
  apt("lutris"), apt("lutris"), manual("https://lutris.net/downloads"),
  "https://lutris.net", "Needs Wine and graphics drivers for Windows games.", "games,wine")

T("heroic", "Heroic Games Launcher", "gaming", "Epic and GOG launcher for Linux", "heroic",
  manual("https://heroicgameslauncher.com/downloads"), manual("https://heroicgameslauncher.com/downloads"),
  winget("HeroicGamesLauncher.HeroicGamesLauncher"),
  "https://heroicgameslauncher.com", "AppImage, Flatpak and distro packages are available.", "games,epic")

T("bottles", "Bottles", "gaming", "Windows app and game bottles for Linux", "bottles",
  manual("https://usebottles.com/download/"), manual("https://usebottles.com/download/"), manual("https://usebottles.com"),
  "https://usebottles.com", "Flatpak is the recommended install; apt may lag.", "wine,games")

T("wine", "Wine", "gaming", "Run Windows applications on Linux", "wine",
  apt("wine"), apt("wine"), "-",
  "https://www.winehq.org", "Windows apps run natively on Windows; use Wine only on Linux. Use a dedicated prefix per application.", "windows,compat")

T("gamemode", "GameMode", "gaming", "On-demand CPU governor and performance tweaks", "gamemode",
  apt("gamemode"), apt("gamemode"), manual("https://github.com/FeralInteractive/gamemode"),
  "https://github.com/FeralInteractive/gamemode", "Enable per game with gamemoderun.", "performance,games")

# ── Kali metapackages ────────────────────────────────────────────────────────
META = [
    ("kali-linux-default", "Kali default desktop tool set"),
    ("kali-linux-headless", "Kali headless tool set"),
    ("kali-linux-large", "Kali large tool set"),
    ("kali-linux-everything", "Every Kali metapackage and tool"),
    ("kali-tools-top10", "Kali top 10 tools"),
    ("kali-tools-information-gathering", "Kali information gathering tools"),
    ("kali-tools-vulnerability", "Kali vulnerability analysis tools"),
    ("kali-tools-web", "Kali web application tools"),
    ("kali-tools-database", "Kali database assessment tools"),
    ("kali-tools-passwords", "Kali password attack tools"),
    ("kali-tools-wireless", "Kali wireless attack tools"),
    ("kali-tools-reverse-engineering", "Kali reverse engineering tools"),
    ("kali-tools-exploitation", "Kali exploitation tools"),
    ("kali-tools-social-engineering", "Kali social engineering tools"),
    ("kali-tools-sniffing-spoofing", "Kali sniffing and spoofing tools"),
    ("kali-tools-post-exploitation", "Kali post-exploitation tools"),
    ("kali-tools-forensics", "Kali forensics tools"),
    ("kali-tools-reporting", "Kali reporting tools"),
    ("kali-tools-crypto-stego", "Kali crypto and steganography tools"),
    ("kali-tools-fuzzing", "Kali fuzzing tools"),
    ("kali-tools-windows-resources", "Kali Windows resource scripts and binaries"),
    ("kali-tools-hardware", "Kali hardware tools"),
    ("kali-tools-802-11", "Kali 802.11 wireless tools"),
    ("kali-tools-bluetooth", "Kali Bluetooth tools"),
    ("kali-tools-rfid", "Kali RFID and NFC tools"),
    ("kali-tools-sdr", "Kali software-defined radio tools"),
    ("kali-tools-voip", "Kali VoIP tools"),
]
for _id, _desc in META:
    T(_id, _id, "metapackage", _desc, "-", "-", apt(_id), "-",
      "https://www.kali.org/tools/kali-meta/", "Kali metapackage; large download and disk footprint.", "kali,metapackage")

# ── additional desktop and security tools ────────────────────────────────────
T("protonvpn", "Proton VPN", "privacy", "Privacy-focused VPN client", "protonvpn-app",
  manual("https://protonvpn.com/support/official-linux-vpn/"), manual("https://protonvpn.com/support/official-linux-vpn/"),
  winget("Proton.ProtonVPN"),
  "https://protonvpn.com", "Use the official repository or the Windows app; review kill-switch settings.", "vpn,privacy")

T("opera", "Opera", "browser", "Chromium-based browser with built-in extras", "opera",
  manual("https://www.opera.com/download"), manual("https://www.opera.com/download"),
  winget("Opera.Opera"),
  "https://www.opera.com", "Sync and built-in services are optional but enabled by default.", "browser")

T("whatsapp", "WhatsApp Desktop", "communication", "Desktop client for WhatsApp", "whatsapp",
  manual("https://www.whatsapp.com/download"), manual("https://www.whatsapp.com/download"),
  manual("https://www.whatsapp.com/download"),
  "https://www.whatsapp.com", "The phone must stay linked; use the official download or Microsoft Store app.", "messenger")

T("evolution", "Evolution", "communication", "GNOME mail, calendar and contacts suite", "evolution",
  apt("evolution"), apt("evolution"), "-",
  "https://wiki.gnome.org/Apps/Evolution", "Supports Exchange, EWS, IMAP and CalDAV.", "mail,calendar")

T("mailspring", "Mailspring", "communication", "IMAP and SMTP mail client with unified inbox", "mailspring",
  snap("mailspring"), manual("https://getmailspring.com/download"),
  winget("Foundry376.Mailspring"),
  "https://getmailspring.com", "Free tier uses Mailspring ID; pro features are optional.", "mail")

T("cursor", "Cursor", "development", "AI-first code editor built on VS Code", "cursor",
  manual("https://www.cursor.com/downloads"), manual("https://www.cursor.com/downloads"),
  manual("https://www.cursor.com/downloads"),
  "https://www.cursor.com", "Review privacy settings before opening sensitive repositories.", "editor,ai")

T("sublime-text", "Sublime Text", "development", "Fast text editor with a large plugin ecosystem", "subl",
  snap("sublime-text", classic=True), manual("https://www.sublimetext.com/download"),
  winget("SublimeHQ.SublimeText.4"),
  "https://www.sublimetext.com", "Licensed software; the evaluation build is fully functional.", "editor")

T("intellij-idea", "IntelliJ IDEA Community", "development", "JVM IDE with Java, Kotlin and Android support", "idea",
  snap("intellij-idea-community", classic=True), manual("https://www.jetbrains.com/idea/download/"),
  winget("JetBrains.IntelliJIDEA.Community"),
  "https://www.jetbrains.com/idea/", "Community edition is free; Ultimate is commercial.", "ide,java")

T("pycharm", "PyCharm Community", "development", "Python IDE with debugging, refactoring and test tools", "pycharm",
  manual("https://www.jetbrains.com/pycharm/download/"), manual("https://www.jetbrains.com/pycharm/download/"),
  winget("JetBrains.PyCharm.Community"),
  "https://www.jetbrains.com/pycharm/", "Community edition is free; Toolbox can manage updates.", "ide,python")

T("visual-studio", "Visual Studio 2022 Community", "development", "Microsoft's full Windows IDE", "devenv",
  "-", "-", winget("Microsoft.VisualStudio.2022.Community"),
  "https://visualstudio.microsoft.com/vs/community/", "Windows-only; select workloads during install.", "ide,windows")

T("dotnet-sdk", ".NET SDK", "development", ".NET build and runtime toolchain", "dotnet",
  apt("dotnet-sdk-8.0"), manual("https://learn.microsoft.com/dotnet/core/install/linux"),
  winget("Microsoft.DotNet.SDK.8"),
  "https://dotnet.microsoft.com", "Ubuntu ships .NET 8; use the Microsoft feed for other versions.", "dotnet,runtime")

T("maven", "Apache Maven", "development", "Java project build and dependency manager", "mvn",
  apt("maven"), apt("maven"), choco("maven"),
  "https://maven.apache.org", "Set JAVA_HOME before the first build.", "java,build")

T("gradle", "Gradle", "development", "JVM build automation and dependency manager", "gradle",
  apt("gradle"), apt("gradle"), choco("gradle"),
  "https://gradle.org", "Use the wrapper in projects for reproducible versions.", "java,build")

T("php", "PHP", "development", "Server-side scripting language and CLI", "php",
  apt("php"), apt("php"), choco("php"),
  "https://www.php.net", "Install extensions such as php-mysql separately on Linux.", "php,language")

T("ruby", "Ruby", "development", "Dynamic language and RubyGems toolchain", "ruby",
  apt("ruby"), apt("ruby"), choco("ruby"),
  "https://www.ruby-lang.org", "Use rbenv or rvm for per-project versions.", "ruby,language")

T("kotlin", "Kotlin", "development", "Kotlin compiler and command-line tools", "kotlinc",
  apt("kotlin"), apt("kotlin"), choco("kotlin"),
  "https://kotlinlang.org", "The compiler needs a JDK; Gradle usually manages the version.", "kotlin,jvm")

T("insomnia", "Insomnia", "development", "REST, GraphQL and gRPC API client", "insomnia",
  snap("insomnia"), manual("https://insomnia.rest/download"),
  winget("Insomnia.Insomnia"),
  "https://insomnia.rest", "Keep secrets in environment variables, not exported workspaces.", "api,http")

T("gitkraken", "GitKraken", "development", "Graphical Git client with hosted integrations", "gitkraken",
  snap("gitkraken", classic=True), manual("https://www.gitkraken.com/download"),
  winget("Axosoft.GitKraken"),
  "https://www.gitkraken.com", "Free tier requires an account; repositories stay local.", "git,gui")

T("alacritty", "Alacritty", "terminal", "GPU-accelerated terminal emulator", "alacritty",
  apt("alacritty"), apt("alacritty"), winget("Alacritty.Alacritty"),
  "https://alacritty.org", "Configuration lives in alacritty.toml.", "terminal,gpu")

T("kitty", "kitty", "terminal", "Fast GPU terminal with tabs and splits", "kitty",
  apt("kitty"), apt("kitty"), "-",
  "https://sw.kovidgoyal.net/kitty/", "Linux and macOS only; use Windows Terminal on Windows.", "terminal,gpu")

T("nushell", "Nushell", "terminal", "Structured-data shell with typed pipelines", "nu",
  cargo("nu"), cargo("nu"), winget("Nushell.Nushell"),
  "https://www.nushell.sh", "Set it as a login shell only after testing your profile.", "shell")

T("wezterm", "WezTerm", "terminal", "GPU terminal multiplexer and emulator", "wezterm",
  manual("https://wezfurlong.org/wezterm/install/linux.html"),
  manual("https://wezfurlong.org/wezterm/install/linux.html"),
  manual("https://wezfurlong.org/wezterm/install/windows.html"),
  "https://wezfurlong.org/wezterm/", "One binary provides the multiplexer and the GUI.", "terminal")

T("flameshot", "Flameshot", "utility", "Screenshot and annotation tool", "flameshot",
  apt("flameshot"), apt("flameshot"), winget("Flameshot.Flameshot"),
  "https://flameshot.org", "Bind a desktop shortcut for fast captures.", "screenshot")

T("copyq", "CopyQ", "utility", "Clipboard manager with history and scripting", "copyq",
  apt("copyq"), apt("copyq"), manual("https://hluk.github.io/CopyQ/"),
  "https://hluk.github.io/CopyQ/", "Exclude password managers from history if needed.", "clipboard")

T("gnome-tweaks", "GNOME Tweaks", "utility", "Desktop appearance and behaviour settings", "gnome-tweaks",
  apt("gnome-tweaks"), apt("gnome-tweaks"), "-",
  "https://wiki.gnome.org/Apps/Tweaks", "GNOME-oriented; other desktops have their own settings.", "desktop,gnome")

T("stacer", "Stacer", "utility", "Linux system cleaner and resource monitor", "stacer",
  apt("stacer"), apt("stacer"), "-",
  "https://oguzhaninan.github.io/Stacer-Web/", "Review every cleanup action before applying it.", "cleanup,monitor")

T("localsend", "LocalSend", "utility", "Cross-platform local file sharing without a cloud", "localsend",
  snap("localsend"), manual("https://localsend.org/download"),
  winget("LocalSend.LocalSend"),
  "https://localsend.org", "Devices must be on the same network; approve each transfer.", "share,lan")

T("microsoft-powertoys", "Microsoft PowerToys", "utility", "Windows productivity and window-management utilities", "PowerToys",
  "-", "-", winget("Microsoft.PowerToys"),
  "https://learn.microsoft.com/windows/powertoys/", "Windows-only; enable only the modules you need.", "windows,productivity")

T("notepad-plus-plus", "Notepad++", "utility", "Windows text and source editor", "notepad++",
  "-", "-", winget("Notepad++.Notepad++"),
  "https://notepad-plus-plus.org", "Windows-only; plugins are third-party code.", "editor,windows")

T("sharex", "ShareX", "utility", "Screen capture, recording and sharing tool", "ShareX",
  "-", "-", winget("ShareX.ShareX"),
  "https://getsharex.com", "Review upload destinations before using automatic uploads.", "screenshot,windows")

T("windirstat", "WinDirStat", "utility", "Disk usage visualizer for Windows", "windirstat",
  "-", "-", winget("WinDirStat.WinDirStat"),
  "https://windirstat.net", "Run as administrator for full coverage of protected folders.", "disk,windows")

T("handbrake", "HandBrake", "media", "Video transcoder with presets and filters", "ghb",
  apt("handbrake"), apt("handbrake"), winget("HandBrake.HandBrake"),
  "https://handbrake.fr", "Hardware encoders are faster but can reduce quality per bitrate.", "video,transcode")

T("shotcut", "Shotcut", "media", "Cross-platform non-linear video editor", "shotcut",
  apt("shotcut"), apt("shotcut"), winget("Meltytech.Shotcut"),
  "https://www.shotcut.org", "Proxy editing helps on older machines.", "video,editor")

T("darktable", "darktable", "media", "Photography workflow and raw developer", "darktable",
  apt("darktable"), apt("darktable"), winget("darktable.darktable"),
  "https://www.darktable.org", "Non-destructive editing; keep a catalog backup.", "photo,raw")

T("digikam", "digiKam", "media", "Photo management and editing suite", "digikam",
  apt("digikam"), apt("digikam"), winget("KDE.digiKam"),
  "https://www.digikam.org", "Large libraries benefit from a database backup.", "photo,library")

T("lmms", "LMMS", "media", "Digital audio workstation and beat maker", "lmms",
  apt("lmms"), apt("lmms"), winget("LMMS.LMMS"),
  "https://lmms.io", "Install VST support separately if needed.", "audio,daw")

T("musescore", "MuseScore", "media", "Music notation and score editor", "mscore3",
  apt("musescore3"), apt("musescore3"), winget("Musescore.Musescore"),
  "https://musescore.org", "Ubuntu ships MuseScore 3; Windows installs the current release.", "music,notation")

T("kodi", "Kodi", "media", "Home theatre and media center", "kodi",
  apt("kodi"), apt("kodi"), winget("XBMCFoundation.Kodi"),
  "https://kodi.tv", "Enable remote control only on trusted networks.", "media,hTPC")

T("anki", "Anki", "office", "Spaced-repetition flashcard system", "anki",
  apt("anki"), manual("https://apps.ankiweb.net/"), winget("Anki.Anki"),
  "https://apps.ankiweb.net/", "Sync requires an AnkiWeb account; local decks work offline.", "study,flashcards")

T("microsoft-office", "Microsoft 365 Apps", "office", "Word, Excel, PowerPoint and Outlook", "winword",
  "-", "-", winget("Microsoft.Office"),
  "https://www.microsoft.com/microsoft-365", "Windows-only installer; a license is required.", "office,windows")

T("wps-office", "WPS Office", "office", "Office suite compatible with Microsoft formats", "wps",
  manual("https://www.wps.com/download/"), manual("https://www.wps.com/download/"),
  manual("https://www.wps.com/download/"),
  "https://www.wps.com", "Free tier includes ads and cloud prompts; review privacy settings.", "office")

T("evernote", "Evernote", "office", "Note-taking and personal knowledge base", "evernote",
  "-", "-", winget("Evernote.Evernote"),
  "https://evernote.com", "Windows-only; sync requires an account.", "notes,windows")

T("notion", "Notion", "office", "Notes, documents, databases and project workspaces", "notion",
  "-", "-", winget("Notion.Notion"),
  "https://www.notion.so", "Windows-only desktop app; the web app works everywhere.", "notes,wiki")

T("gnome-boxes", "GNOME Boxes", "virtualization", "Simple virtual machine manager for GNOME", "gnome-boxes",
  apt("gnome-boxes"), apt("gnome-boxes"), "-",
  "https://wiki.gnome.org/Apps/Boxes", "Good for quick local VMs; use virt-manager for advanced control.", "vm,gnome")

T("vmware-workstation", "VMware Workstation Pro", "virtualization", "Desktop hypervisor for Windows and Linux", "vmware",
  manual("https://support.broadcom.com/group/ecx/productdownloads?subfamily=VMware%20Workstation%20Pro"),
  manual("https://support.broadcom.com/group/ecx/productdownloads?subfamily=VMware%20Workstation%20Pro"),
  manual("https://support.broadcom.com/group/ecx/productdownloads?subfamily=VMware%20Workstation%20Pro"),
  "https://www.vmware.com/products/workstation-pro.html", "Broadcom account required; free for personal use. Not currently in the winget community repository.", "vm,hypervisor")

T("docker-desktop", "Docker Desktop", "container", "Docker Engine with a desktop dashboard", "docker",
  manual("https://docs.docker.com/desktop/install/linux/"),
  manual("https://docs.docker.com/desktop/install/linux/"),
  winget("Docker.DockerDesktop"),
  "https://www.docker.com/products/docker-desktop/", "On Linux, docker.io plus the compose plugin is often lighter.", "docker,container")

T("podman-desktop", "Podman Desktop", "container", "Desktop UI for Podman and Kubernetes", "podman-desktop",
  manual("https://podman-desktop.io/downloads"), manual("https://podman-desktop.io/downloads"),
  winget("RedHat.Podman-Desktop"),
  "https://podman-desktop.io", "Rootless containers by default.", "podman,container")

T("rancher-desktop", "Rancher Desktop", "container", "Kubernetes and container runtime for desktops", "rancher-desktop",
  manual("https://rancherdesktop.io/"), manual("https://rancherdesktop.io/"),
  winget("SUSE.RancherDesktop"),
  "https://rancherdesktop.io", "Choose containerd or moby and set the Kubernetes version.", "kubernetes,container")

T("nerdctl", "nerdctl", "container", "Docker-compatible CLI for containerd", "nerdctl",
  go("github.com/containerd/nerdctl/v2/cmd/nerdctl"), go("github.com/containerd/nerdctl/v2/cmd/nerdctl"),
  go("github.com/containerd/nerdctl/v2/cmd/nerdctl"),
  "https://github.com/containerd/nerdctl", "Needs a running containerd; some features need root.", "containerd,cli")

T("sqlitebrowser", "DB Browser for SQLite", "database", "SQLite database editor and visualizer", "sqlitebrowser",
  apt("sqlitebrowser"), apt("sqlitebrowser"), winget("DBBrowserForSQLite.DBBrowserForSQLite"),
  "https://sqlitebrowser.org", "Back up a database before editing it.", "sqlite,gui")

T("beekeeper-studio", "Beekeeper Studio", "database", "SQL client for many databases", "beekeeper-studio",
  manual("https://www.beekeeperstudio.io/get"), manual("https://www.beekeeperstudio.io/get"),
  winget("beekeeper-studio.beekeeper-studio"),
  "https://www.beekeeperstudio.io", "Keep production credentials in a secrets manager.", "sql,gui")

T("mysql-workbench", "MySQL Workbench", "database", "MySQL administration and modelling tool", "mysql-workbench",
  manual("https://dev.mysql.com/downloads/workbench/"), manual("https://dev.mysql.com/downloads/workbench/"),
  manual("https://dev.mysql.com/downloads/workbench/"),
  "https://dev.mysql.com/downloads/workbench/", "Oracle's builds are the upstream option.", "mysql,gui")

T("arduino", "Arduino IDE", "hardware", "Arduino board programming environment", "arduino",
  apt("arduino"), apt("arduino"), winget("ArduinoSA.IDE.stable"),
  "https://www.arduino.cc/en/software", "Add your user to the dialout group for serial access on Linux.", "arduino,microcontroller")

T("kicad", "KiCad", "hardware", "PCB design and electronics schematic suite", "kicad",
  apt("kicad"), apt("kicad"), winget("KiCad.KiCad"),
  "https://www.kicad.org", "Install symbol and footprint libraries with the app.", "pcb,electronics")

T("platformio", "PlatformIO Core", "hardware", "Embedded build system and library manager", "pio",
  pipx("platformio"), pipx("platformio"), pipx("platformio"),
  "https://platformio.org", "Usually driven through VS Code or the pio CLI.", "embedded,build")

T("minicom", "Minicom", "hardware", "Serial terminal and modem control", "minicom",
  apt("minicom"), apt("minicom"), "-",
  "https://salsa.debian.org/minicom-team/minicom", "Find the device with dmesg before connecting.", "serial,terminal")

T("picocom", "picocom", "hardware", "Minimal serial console client", "picocom",
  apt("picocom"), apt("picocom"), "-",
  "https://github.com/maxistar/picocom", "Quit with Ctrl-A Ctrl-X by default.", "serial,terminal")

T("bladerf", "bladeRF", "hardware", "Nuand bladeRF SDR command-line tools", "bladeRF-cli",
  apt("bladerf"), apt("bladerf"), manual("https://www.nuand.com/install-windows/"),
  "https://www.nuand.com", "Install the FPGA image before first use.", "sdr,radio")

T("mangohud", "MangoHud", "gaming", "Vulkan/OpenGL performance overlay", "mangohud",
  apt("mangohud"), apt("mangohud"), "-",
  "https://github.com/flightlessmango/MangoHud", "Launch games with mangohud %command% in Steam.", "overlay,gaming")

T("winetricks", "Winetricks", "gaming", "Wine prefix and runtime component manager", "winetricks",
  apt("winetricks"), apt("winetricks"), "-",
  "https://github.com/Winetricks/winetricks", "Use a dedicated WINEPREFIX per game.", "wine,gaming")

T("prismlauncher", "Prism Launcher", "gaming", "Minecraft launcher with modpack management", "prismlauncher",
  manual("https://prismlauncher.org/download/"), apt("prismlauncher"),
  winget("PrismLauncher.PrismLauncher"),
  "https://prismlauncher.org", "Import an existing Minecraft account; mods are downloaded per instance.", "minecraft,games")

T("protontricks", "Protontricks", "gaming", "Winetricks wrapper for Steam Proton prefixes", "protontricks",
  apt("protontricks"), pipx("protontricks"), "-",
  "https://github.com/Matoking/protontricks", "Close Steam before changing a prefix.", "proton,wine")

T("protonup-qt", "ProtonUp-Qt", "gaming", "Install and manage Proton and Wine builds", "protonup-qt",
  manual("https://github.com/DavidoTek/ProtonUp-Qt/releases"), manual("https://github.com/DavidoTek/ProtonUp-Qt/releases"), "-",
  "https://github.com/DavidoTek/ProtonUp-Qt", "Linux-only GUI; choose the Steam compatibility tool after install.", "proton,wine")

T("nethogs", "NetHogs", "network", "Per-process network bandwidth monitor", "nethogs",
  apt("nethogs"), apt("nethogs"), "-",
  "https://github.com/raboof/nethogs", "Needs root to see all processes.", "bandwidth,monitor")

T("iftop", "iftop", "network", "Live interface bandwidth monitor", "iftop",
  apt("iftop"), apt("iftop"), "-",
  "http://www.ex-parrot.com/pdw/iftop/", "Needs root or CAP_NET_RAW.", "bandwidth,monitor")

T("bmon", "bmon", "network", "Bandwidth monitor and rate estimator", "bmon",
  apt("bmon"), apt("bmon"), "-",
  "https://github.com/tgraf/bmon", "Use the curses UI for interactive inspection.", "bandwidth,monitor")

T("netdiscover", "Netdiscover", "network", "ARP-based local network host discovery", "netdiscover",
  apt("netdiscover"), apt("netdiscover"), "-",
  "https://github.com/netdiscover-scanner/netdiscover", "Active mode is noisy; passive mode needs time.", "arp,discovery")

T("arping", "arping", "network", "ARP request tool for local network checks", "arping",
  apt("arping"), apt("arping"), "-",
  "https://github.com/ThomasHabets/arping", "Needs root; useful for duplicate IP detection.", "arp,discovery")

T("tailscale", "Tailscale", "network", "WireGuard-based mesh VPN", "tailscale",
  manual("https://tailscale.com/download/linux"), manual("https://tailscale.com/download/linux"),
  winget("Tailscale.Tailscale"),
  "https://tailscale.com", "Sign in with an identity provider; review ACLs before sharing nodes.", "vpn,mesh")

T("cloudflared", "cloudflared", "network", "Cloudflare Tunnel client", "cloudflared",
  manual("https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"),
  manual("https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"),
  winget("Cloudflare.cloudflared"),
  "https://developers.cloudflare.com/cloudflare-one/", "Scope tunnel credentials tightly.", "tunnel,cloudflare")

T("ngrok", "ngrok", "network", "Secure tunnels to local services", "ngrok",
  manual("https://ngrok.com/download"), manual("https://ngrok.com/download"),
  winget("Ngrok.Ngrok"),
  "https://ngrok.com", "An account and authtoken are required for most features.", "tunnel,http")

T("frp", "frp", "network", "Fast reverse proxy client and server", "frpc",
  go("github.com/fatedier/frp/cmd/frpc"), go("github.com/fatedier/frp/cmd/frpc"),
  go("github.com/fatedier/frp/cmd/frpc"),
  "https://github.com/fatedier/frp", "Configure TLS and authentication before exposing services.", "tunnel,proxy")

T("gost", "GOST", "network", "Multi-protocol proxy and tunnel toolkit", "gost",
  go("github.com/ginuerzh/gost/cmd/gost"), go("github.com/ginuerzh/gost/cmd/gost"),
  go("github.com/ginuerzh/gost/cmd/gost"),
  "https://github.com/ginuerzh/gost", "Powerful but easy to misconfigure; restrict listeners.", "proxy,tunnel")

T("wavemon", "wavemon", "wireless", "Wi-Fi signal and connection monitor", "wavemon",
  apt("wavemon"), apt("wavemon"), "-",
  "https://github.com/uoaerg/wavemon", "Useful for site surveys and roaming checks.", "wifi,monitor")

T("ubertooth", "Ubertooth", "wireless", "Bluetooth Low Energy sniffing tools", "ubertooth-btle",
  apt("ubertooth"), apt("ubertooth"), "-",
  "https://ubertooth.readthedocs.io/", "Requires Ubertooth hardware and udev rules.", "bluetooth,sdr")

T("ideviceinstaller", "ideviceinstaller", "mobile", "Install and manage iOS apps from a computer", "ideviceinstaller",
  apt("ideviceinstaller"), apt("ideviceinstaller"), "-",
  "https://libimobiledevice.org/", "Requires usbmuxd and a trusted iOS device.", "ios,device")

T("sherlock", "Sherlock", "recon", "Find usernames across social networks", "sherlock",
  apt("sherlock"), apt("sherlock"), pipx("sherlock-project"),
  "https://github.com/sherlock-project/sherlock", "Use only for authorized research; respect site terms.", "osint,username")

T("holehe", "Holehe", "recon", "Check where an email address is registered", "holehe",
  pipx("holehe"), pipx("holehe"), pipx("holehe"),
  "https://github.com/megadose/holehe", "Addresses can be rate-limited; avoid unnecessary checks.", "osint,email")

T("bbot", "BBOT", "recon", "Reconnaissance and attack-surface automation", "bbot",
  pipx("bbot"), pipx("bbot"), pipx("bbot"),
  "https://github.com/blacklanternsecurity/bbot", "Scope your targets and review module API usage.", "osint,automation")

T("pypykatz", "Pypykatz", "ad", "Python implementation of Mimikatz parsing", "pypykatz",
  pipx("pypykatz"), pipx("pypykatz"), pipx("pypykatz"),
  "https://github.com/skelsec/pypykatz", "Handles credential material; protect the output.", "credentials,ad")

T("lsassy", "Lsassy", "ad", "Remote LSASS dumping and parsing", "lsassy",
  pipx("lsassy"), pipx("lsassy"), pipx("lsassy"),
  "https://github.com/Hackndo/lsassy", "Authorized Windows targets only; EDR will notice.", "credentials,ad")

T("coercer", "Coercer", "ad", "Coerce Windows servers into authenticating", "coercer",
  pipx("coercer"), apt("coercer"), pipx("coercer"),
  "https://github.com/p0dalirius/Coercer", "Use in lab or authorized assessments only.", "ad,coerce")

T("hayabusa", "Hayabusa", "forensics", "Windows event log threat hunting and timeline tool", "hayabusa",
  manual("https://github.com/Yamato-Security/hayabusa/releases"),
  manual("https://github.com/Yamato-Security/hayabusa/releases"),
  manual("https://github.com/Yamato-Security/hayabusa/releases"),
  "https://github.com/Yamato-Security/hayabusa", "Use current Sigma rules; review false positives.", "windows,evtx")

T("crowdsec", "CrowdSec", "defense", "Collaborative intrusion detection and remediation", "cscli",
  apt("crowdsec"), apt("crowdsec"), manual("https://github.com/crowdsecurity/crowdsec"),
  "https://www.crowdsec.net", "Review scenarios and ban decisions before enabling remediation.", "ids,ips")

T("caldera", "MITRE Caldera", "exploitation", "Automated adversary emulation platform", "caldera",
  manual("https://github.com/mitre/caldera"), apt("caldera"), manual("https://github.com/mitre/caldera"),
  "https://caldera.mitre.org", "Run only in isolated lab infrastructure.", "adversary,automation")

T("peda", "PEDA", "reversing", "Python exploit development assistance for GDB", "peda",
  manual("https://github.com/longld/peda"), manual("https://github.com/longld/peda"),
  manual("https://github.com/longld/peda"),
  "https://github.com/longld/peda", "GDB plugin; source peda.py or install with gdbinit.", "gdb,exploit")

T("kubeaudit", "Kubeaudit", "cloudsec", "Kubernetes security and configuration audits", "kubeaudit",
  manual("https://github.com/Shopify/kubeaudit"), manual("https://github.com/Shopify/kubeaudit"),
  manual("https://github.com/Shopify/kubeaudit"),
  "https://github.com/Shopify/kubeaudit", "Build from source with go build -o kubeaudit ./cmd, or use the container image. Use kubeconfig context carefully; it can audit many clusters.", "kubernetes,audit")

T("kubesec", "Kubesec", "cloudsec", "Security risk analysis for Kubernetes resources", "kubesec",
  go("github.com/controlplaneio/kubesec/v2/cmd/kubesec"), go("github.com/controlplaneio/kubesec/v2/cmd/kubesec"),
  go("github.com/controlplaneio/kubesec/v2/cmd/kubesec"),
  "https://kubesec.io", "Can run as a CLI or admission webhook.", "kubernetes,scan")

T("terrascan", "Terrascan", "cloudsec", "Static analysis for infrastructure as code", "terrascan",
  go("github.com/tenable/terrascan/cmd/terrascan"), go("github.com/tenable/terrascan/cmd/terrascan"),
  go("github.com/tenable/terrascan/cmd/terrascan"),
  "https://github.com/tenable/terrascan", "Pin policy versions in CI.", "iac,scan")

# ── bundles ──────────────────────────────────────────────────────────────────
BUNDLES = [
    ("starter", "First-pass recon, web, capture, cracking, reversing and a vault",
     "nmap subfinder httpx nuclei ffuf gobuster sqlmap wireshark hashcat john ghidra volatility3 keepassxc"),
    ("recon", "Subdomains, DNS, probing, crawling, URL history and OSINT identities",
     "subfinder httpx dnsx naabu katana gau waybackurls assetfinder amass nuclei theharvester sherlock holehe bbot"),
    ("web", "Proxies, content discovery, parameter and CMS testing",
     "zaproxy burpsuite mitmproxy ffuf feroxbuster dirsearch arjun dalfox sqlmap wpscan nuclei"),
    ("network", "Capture, MITM, tunnels, IDS, pivoting and bandwidth checks",
     "wireshark tshark tcpdump ngrep socat chisel bettercap responder suricata zeek proxychains tailscale cloudflared ngrok nethogs iftop"),
    ("wireless", "Wi-Fi and Bluetooth auditing with external adapters",
     "aircrack-ng airgeddon wifite kismet reaver hcxdumptool hcxtools wifiphisher fluxion wavemon ubertooth"),
    ("exploitation", "Frameworks, shell handling, adversary emulation and exploit development",
     "metasploit exploitdb sliver caldera pwntools pwncat-cs ropper ropgadget one-gadget"),
    ("credentials", "Cracking, spraying and wordlists",
     "hashcat john hydra medusa patator crunch seclists ophcrack mimikatz pypykatz lsassy"),
    ("ad", "Active Directory collection and abuse from an authorized host",
     "bloodhound sharphound impacket netexec mitm6 certipy-ad kerbrute rubeus smbmap evil-winrm pypykatz lsassy coercer"),
    ("reversing", "Static and dynamic analysis for binaries, APKs and malware",
     "ghidra radare2 rizin gdb pwndbg peda jadx apktool frida-tools objection capa floss binwalk sysinternals"),
    ("forensics", "Memory, disk, carving, metadata, timelines, logs and Windows event hunting",
     "autopsy sleuthkit volatility3 plaso bulk-extractor foremost testdisk exiftool yara oletools chainsaw hayabusa velociraptor"),
    ("defense", "Auditing, anti-malware, integrity, IDS and network defense",
     "lynis rkhunter chkrootkit clamav ufw fail2ban aide osquery yara suricata wazuh-agent crowdsec sysmon"),
    ("privacy", "Vaults, encryption, VPN and anonymous browsing",
     "tor torbrowser-launcher mullvad-vpn protonvpn tailscale wireguard-tools openvpn keepassxc veracrypt gnupg age nextcloud-desktop"),
    ("cloud", "Containers, supply chain, Kubernetes and cloud posture",
     "trivy grype syft cosign osv-scanner gitleaks trufflehog checkov prowler kubescape kubeaudit kubesec terrascan kubectl helm k9s"),
    ("mobile", "Android and iOS app analysis and device control",
     "adb fastboot scrcpy mobsf androguard apkid apkleaks frida-tools objection ideviceinstaller"),
    ("hardware", "SDR, RFID, NFC, JTAG, firmware and embedded development",
     "hackrf rtl-sdr gqrx-sdr gnuradio urh proxmark3 mfoc libnfc-bin openocd flashrom pulseview arduino kicad platformio minicom picocom bladerf"),
    ("phishing", "Authorized awareness and social-engineering simulations",
     "set gophish evilginx2 king-phisher wifiphisher zphisher"),
    ("dev", "Editors, IDEs, compilers, runtimes and API tooling",
     "vscode cursor sublime-text neovim intellij-idea pycharm git gh lazygit make cmake gcc clang go nodejs python java dotnet-sdk maven gradle php ruby kotlin jq yq httpie insomnia shellcheck terraform ansible"),
    ("desktop", "Everyday desktop essentials",
     "firefox google-chrome libreoffice thunderbird vlc gimp keepassxc remmina timeshift 7zip flameshot copyq localsend"),
    ("media", "Video, photo, audio and home theatre",
     "vlc obs-studio handbrake shotcut kdenlive darktable digikam gimp krita inkscape blender audacity lmms musescore kodi ffmpeg"),
    ("office", "Documents, notes, research and study",
     "libreoffice onlyoffice wps-office microsoft-office obsidian joplin logseq notion evernote zotero calibre anki okular"),
    ("terminal", "Shells, terminals, prompts and command-line upgrades",
     "tmux zsh fish starship fzf bat eza ripgrep fd btop fastfetch zoxide alacritty kitty wezterm nushell oh-my-posh"),
    ("database", "Database engines and SQL clients",
     "postgresql mysql mariadb sqlite redis mongodb dbeaver pgadmin sqlitebrowser beekeeper-studio mysql-workbench"),
    ("virtualization", "Virtual machines, images and local labs",
     "virtualbox qemu vagrant packer multipass virt-manager gnome-boxes vmware-workstation"),
    ("gaming", "Steam, Wine, Proton and performance overlays",
     "steam lutris heroic bottles wine gamemode mangohud winetricks prismlauncher protontricks protonup-qt"),
    ("communication", "Chat, mail, meetings and calls",
     "discord slack zoom teams telegram signal element whatsapp thunderbird evolution mailspring"),
    ("container", "Container engines, desktop UIs, registries and Kubernetes tooling",
     "docker podman docker-desktop podman-desktop rancher-desktop nerdctl buildah skopeo dive lazydocker kubectl helm k9s kind"),
    ("windows-toolkit", "Windows triage, debugging, productivity and remote access",
     "sysinternals windbg x64dbg dnspy adb fastboot wireshark nmap python git vscode 7zip microsoft-powertoys notepad-plus-plus sharex windirstat"),
    ("kali-everything", "The full Kali metapackage (very large)",
     "kali-linux-everything"),
]

HEADER = "id|name|category|summary|command|ubuntu|kali|windows|homepage|notes|tags"


def check_apt(index_path: str) -> int:
    data = json.loads(Path(index_path).read_text())
    ubuntu = set(data.get("ubuntu", {}))
    kali = set(data.get("kali", {}))
    missing = []
    for row in ROWS:
        tool_id, ubuntu_cell, kali_cell = row[0], row[5], row[6]
        for wanted, cell, names in (("ubuntu", ubuntu_cell, ubuntu), ("kali", kali_cell, kali)):
            for part in cell.split(";"):
                if not part.startswith("apt:"):
                    continue
                pkg = part[4:]
                if pkg and pkg not in names:
                    missing.append((tool_id, wanted, pkg))
    if missing:
        print(f"{len(missing)} apt sources missing from the index:")
        for tool_id, wanted, pkg in missing:
            print(f"  {tool_id:24} {wanted:8} {pkg}")
    else:
        print("all apt sources resolve")
    return 1 if missing else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-apt", metavar="INDEX_JSON", help="verify apt sources against a package index dump")
    parser.add_argument("--strict", action="store_true", help="exit non-zero when apt verification finds gaps")
    args = parser.parse_args()

    ids = [row[0] for row in ROWS]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        print("duplicate ids:", ", ".join(sorted(dupes)))
        return 1

    known_categories = {
        "recon", "web", "network", "wireless", "exploitation", "credentials", "ad",
        "reversing", "forensics", "defense", "privacy", "cloudsec", "mobile",
        "hardware", "phishing", "metapackage", "browser", "communication",
        "development", "terminal", "container", "database", "media", "office",
        "utility", "virtualization", "gaming",
    }
    for row in ROWS:
        if row[2] not in known_categories:
            print(f"unknown category {row[2]!r} in {row[0]}")
            return 1

    out = ROOT / "catalog.psv"
    out.write_text("\n".join([HEADER] + ["|".join(row) for row in ROWS]) + "\n", encoding="utf-8")

    bundle_out = ROOT / "bundles.psv"
    lines = ["name|summary|tools"]
    tool_ids = set(ids)
    for name, summary, tools in BUNDLES:
        missing = [t for t in tools.split() if t not in tool_ids]
        if missing:
            print(f"bundle {name} references unknown tools: {' '.join(missing)}")
            return 1
        lines.append(f"{name}|{summary}|{tools}")
    bundle_out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    cats = {}
    for row in ROWS:
        cats[row[2]] = cats.get(row[2], 0) + 1
    print(f"wrote {out} with {len(ROWS)} tools and {len(BUNDLES)} bundles")
    print("categories: " + ", ".join(f"{k}={v}" for k, v in sorted(cats.items())))

    if args.check_apt:
        return check_apt(args.check_apt) if args.strict else (check_apt(args.check_apt) and 0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
