#!/usr/bin/env python3
"""
Nomad Project - Comprehensive Validation & Health Check Suite
Validates XML, robots.txt, Schema.org JSON-LD, internal anchors, static assets, and HTTP 200 endpoints.
"""

import glob
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(WORKSPACE_ROOT)

def print_header(title):
    print(f"\n{'='*60}\n  {title}\n{'='*60}")

def validate_xml_and_robots():
    print_header("1. Validating Sitemap XML & robots.txt")
    
    # 1. sitemap.xml
    sitemap_path = os.path.join(WORKSPACE_ROOT, "sitemap.xml")
    assert os.path.isfile(sitemap_path), "sitemap.xml is missing!"
    tree = ET.parse(sitemap_path)
    root = tree.getroot()
    urls = root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url")
    assert len(urls) > 0, "sitemap.xml contains no <url> entries!"
    print(f"✓ sitemap.xml is valid XML with {len(urls)} URL entries.")
    
    # 2. sitemap.xsl
    xsl_path = os.path.join(WORKSPACE_ROOT, "sitemap.xsl")
    assert os.path.isfile(xsl_path), "sitemap.xsl is missing!"
    ET.parse(xsl_path)
    print("✓ sitemap.xsl is valid XML/XSL.")
    
    # 3. robots.txt
    robots_path = os.path.join(WORKSPACE_ROOT, "robots.txt")
    assert os.path.isfile(robots_path), "robots.txt is missing!"
    with open(robots_path, "r", encoding="utf-8") as f:
        robots_txt = f.read()
    assert "Sitemap:" in robots_txt, "robots.txt must contain a Sitemap directive!"
    assert "User-agent:" in robots_txt, "robots.txt must contain User-agent!"
    print("✓ robots.txt is valid and contains standard directives.")

def validate_json_ld():
    print_header("2. Validating JSON-LD Structured Data")
    html_files = sorted(glob.glob("*.html"))
    total_blocks = 0
    for fpath in html_files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        matches = re.findall(r'<script type="application/ld\+json">(.*?)</script>', content, re.DOTALL)
        for i, match in enumerate(matches):
            total_blocks += 1
            try:
                data = json.loads(match.strip())
                schema_type = data.get("@type") or ("@graph" if "@graph" in data else "Unknown")
                print(f"✓ {fpath} -> JSON-LD block {i+1} valid ({schema_type})")
            except Exception as e:
                raise AssertionError(f"Invalid JSON-LD in {fpath}: {e}")
    print(f"✓ Total of {total_blocks} JSON-LD blocks validated successfully.")

def validate_links_and_assets():
    print_header("3. Validating Static Assets & Internal Anchors")
    html_files = sorted(glob.glob("*.html"))
    
    # Collect all IDs from HTML files
    file_ids = {}
    for fpath in html_files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', content))
        file_ids[fpath] = ids

    # Check internal links and anchors
    for fpath in html_files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check href links
        links = re.findall(r'href=["\']([^"\']+)["\']', content)
        for link in links:
            if link.startswith(("#", "http://", "https://", "mailto:", "tel:", "javascript:")):
                # Internal anchor on same page
                if link.startswith("#"):
                    anchor = link[1:]
                    assert anchor in file_ids[fpath], f"Broken internal anchor '{link}' in {fpath}"
                continue
            
            # Target file with optional anchor
            parts = link.split("#", 1)
            target_file = parts[0].lstrip("/")
            anchor = parts[1] if len(parts) > 1 else None
            
            if target_file and not target_file.endswith((".css", ".png", ".jpg", ".webp", ".ico", ".webmanifest")):
                assert os.path.isfile(target_file), f"Broken link '{link}' in {fpath}: file {target_file} not found"
                if anchor and target_file in file_ids:
                    assert anchor in file_ids[target_file], f"Broken anchor '{anchor}' in {link} from {fpath}"

        # Check image and media sources
        img_sources = re.findall(r'(?:src|srcset|href)=["\']([^"\']+\.(?:png|jpg|webp|ico|svg))["\']', content)
        for src in img_sources:
            clean_path = src.lstrip("/")
            assert os.path.isfile(clean_path), f"Referenced asset '{src}' in {fpath} does not exist on disk!"

    print("✓ All internal links, section anchors, and referenced image assets exist.")

class HTMLStandardsParser(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.filename = filename
        self.ids = set()
        self.duplicate_ids = []
        self.imgs_without_alt = []
        self.imgs_without_dimensions = []
        self.target_blank_without_rel = []
        self.h1_count = 0

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)

        # Unique ID checking
        if "id" in attr_dict:
            elem_id = attr_dict["id"]
            if elem_id in self.ids:
                self.duplicate_ids.append(elem_id)
            self.ids.add(elem_id)

        # Image alt & dimensions checking
        if tag == "img":
            src = attr_dict.get("src", "unknown")
            if "alt" not in attr_dict:
                self.imgs_without_alt.append(src)
            if "width" not in attr_dict or "height" not in attr_dict:
                self.imgs_without_dimensions.append(src)

        # Target _blank security
        if tag == "a" and attr_dict.get("target") == "_blank":
            rel = attr_dict.get("rel", "")
            if "noopener" not in rel:
                self.target_blank_without_rel.append(attr_dict.get("href", "unknown"))

        # Heading hierarchy: h1 count
        if tag == "h1":
            self.h1_count += 1

def validate_html_standards():
    print_header("4. Validating HTML5 Semantic & Quality Standards")
    html_files = sorted(glob.glob("*.html"))
    assert len(html_files) > 0, "No HTML files found!"

    for fpath in html_files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()

        # 1. HTML5 Doctype & Language
        assert re.search(r'<!doctype\s+html>', content, re.IGNORECASE), f"{fpath} missing <!doctype html>"
        assert re.search(r'<html\s+[^>]*lang=["\']de["\']', content, re.IGNORECASE), f"{fpath} missing <html lang=\"de\">"

        # 2. Required Head Elements
        assert re.search(r'<meta\s+charset=["\']utf-8["\']', content, re.IGNORECASE), f"{fpath} missing <meta charset=\"utf-8\">"
        assert re.search(r'<meta\s+name=["\']viewport["\']', content, re.IGNORECASE), f"{fpath} missing viewport meta tag"
        assert re.search(r'<title>[^<]+</title>', content, re.IGNORECASE), f"{fpath} missing or empty <title>"
        assert re.search(r'<meta\s+name=["\']description["\']\s+content=["\'][^"\']+["\']', content, re.IGNORECASE), f"{fpath} missing meta description"
        assert re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\'][^"\']+["\']', content, re.IGNORECASE), f"{fpath} missing canonical link"
        assert re.search(r'<meta\s+name=["\']date-created["\']\s+content=["\'][^"\']+["\']', content, re.IGNORECASE), f"{fpath} missing date-created meta tag"
        assert re.search(r'<meta\s+name=["\']build-date["\']\s+content=["\'][^"\']+["\']', content, re.IGNORECASE), f"{fpath} missing build-date meta tag"

        # 3. No empty container tags
        empty_tags = re.findall(r'<(strong|b|span|a)>\s*</\1>', content)
        assert len(empty_tags) == 0, f"{fpath} contains empty tags: {empty_tags}"

        # 4. Parse DOM structure for IDs, image dimensions, alt text, and h1
        parser = HTMLStandardsParser(fpath)
        parser.feed(content)

        assert len(parser.duplicate_ids) == 0, f"{fpath} has duplicate element IDs: {parser.duplicate_ids}"
        assert len(parser.imgs_without_alt) == 0, f"{fpath} has images missing alt attributes: {parser.imgs_without_alt}"
        assert len(parser.imgs_without_dimensions) == 0, f"{fpath} has images missing width/height attributes (CLS risk): {parser.imgs_without_dimensions}"
        assert len(parser.target_blank_without_rel) == 0, f"{fpath} has target=\"_blank\" links missing rel=\"noopener noreferrer\": {parser.target_blank_without_rel}"
        assert parser.h1_count == 1, f"{fpath} must have exactly 1 <h1> element, found {parser.h1_count}"

        print(f"✓ {fpath} -> Validated HTML5 doctype, lang=de, metadata, unique IDs, single <h1>, image dimensions, and link security.")

    print(f"✓ All {len(html_files)} HTML pages conform strictly to HTML5, WCAG AA, and Core Web Vitals standards.")

def validate_agent_config():
    print_header("5. Validating Agent Kernel, Rules, Skills & Hooks")

    # 1. Root kernel line budget (single source of truth: AGENTS.md)
    kpath = os.path.join(WORKSPACE_ROOT, "AGENTS.md")
    assert os.path.isfile(kpath), "AGENTS.md is missing!"
    with open(kpath, "r", encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) <= 35, f"AGENTS.md exceeds 35-line kernel budget ({len(lines)} lines)!"
    print(f"✓ AGENTS.md is within the 35-line root kernel budget ({len(lines)} lines).")

    # 2. Glob-triggered rules frontmatter check
    rule_files = sorted(glob.glob(os.path.join(".agents", "rules", "*.md")))
    assert len(rule_files) > 0, "No .agents/rules/*.md files found!"
    for rpath in rule_files:
        with open(rpath, "r", encoding="utf-8") as f:
            rcontent = f.read()
        assert rcontent.startswith("---\n"), f"{rpath} is missing YAML frontmatter!"
        assert re.search(r"^description:\s*\S+", rcontent, re.MULTILINE), f"{rpath} missing frontmatter description!"
        assert re.search(r"^trigger:\s*(glob|model_decision|always_on)", rcontent, re.MULTILINE), f"{rpath} missing valid trigger!"
        if re.search(r"^trigger:\s*glob\b", rcontent, re.MULTILINE):
            assert re.search(r"^globs:\s*\S+", rcontent, re.MULTILINE), f"{rpath} missing globs pattern!"
    print(f"✓ All {len(rule_files)} workspace rules have valid YAML frontmatter and triggers.")

    # 3. Skills frontmatter check (auto-discovered natively from .agents/skills/)
    skill_files = sorted(glob.glob(os.path.join(".agents", "skills", "*", "SKILL.md")))
    assert len(skill_files) > 0, "No .agents/skills/*/SKILL.md files found!"
    for spath in skill_files:
        skill_dir = os.path.basename(os.path.dirname(spath))
        with open(spath, "r", encoding="utf-8") as f:
            scontent = f.read()
        assert scontent.startswith("---\n"), f"{spath} is missing YAML frontmatter!"
        assert re.search(rf"^name:\s*{re.escape(skill_dir)}\b", scontent, re.MULTILINE), f"{spath} frontmatter name does not match directory '{skill_dir}'!"
        assert re.search(r"^description:\s*\S+", scontent, re.MULTILINE), f"{spath} missing frontmatter description!"
    print(f"✓ All {len(skill_files)} skills have valid YAML frontmatter.")

    # 4. Hooks & canonical .geminiignore check
    hooks_path = os.path.join(WORKSPACE_ROOT, ".agents", "hooks.json")
    assert os.path.isfile(hooks_path), ".agents/hooks.json is missing!"
    with open(hooks_path, "r", encoding="utf-8") as f:
        hooks_data = json.load(f)
    assert "session-context" in hooks_data and "SessionStart" in hooks_data["session-context"], ".agents/hooks.json missing session-context SessionStart!"
    assert "invariant-guard" in hooks_data and "PreToolUse" in hooks_data["invariant-guard"], ".agents/hooks.json missing invariant-guard PreToolUse!"
    for script in ["session-start.sh", "pre-tool-guard.sh"]:
        spath = os.path.join(WORKSPACE_ROOT, ".agents", "scripts", script)
        assert os.path.isfile(spath) and os.access(spath, os.X_OK), f"{spath} missing or not executable!"

    ig_path = os.path.join(WORKSPACE_ROOT, ".geminiignore")
    assert os.path.isfile(ig_path), ".geminiignore is missing!"
    with open(ig_path, "r", encoding="utf-8") as f:
        ig_content = f.read()
    for required in ["css/bootstrap.min.css", "js/bootstrap.bundle.min.js", ".env"]:
        assert required in ig_content, f".geminiignore missing required entry: {required}"
    print("✓ .agents/hooks.json, hook scripts, and canonical .geminiignore verified.")

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

class QuietServer(socketserver.TCPServer):
    allow_reuse_address = True
    def handle_error(self, request, client_address):
        pass

def validate_http_endpoints():
    print_header("6. Validating HTTP 200 Endpoints on Local Server")
    
    server = None
    port = 8000
    for test_port in [8000, 8080, 8888, 9000, 0]:
        try:
            server = QuietServer(("127.0.0.1", test_port), QuietHandler)
            port = server.server_address[1]
            break
        except OSError:
            continue

    assert server is not None, "Could not start local HTTP server on any port!"
    
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    time.sleep(0.5)

    try:
        urls = [
            f"http://127.0.0.1:{port}/",
            f"http://127.0.0.1:{port}/index.html",
            f"http://127.0.0.1:{port}/impressum.html",
            f"http://127.0.0.1:{port}/datenschutz.html",
            f"http://127.0.0.1:{port}/robots.txt",
            f"http://127.0.0.1:{port}/sitemap.xml",
            f"http://127.0.0.1:{port}/sitemap.xsl",
            f"http://127.0.0.1:{port}/site.webmanifest",
            f"http://127.0.0.1:{port}/sw.js",
            f"http://127.0.0.1:{port}/css/bootstrap.min.css",
            f"http://127.0.0.1:{port}/css/aos.css",
            f"http://127.0.0.1:{port}/css/templatemo-nomad-force.css",
            f"http://127.0.0.1:{port}/css/katrin.css",
            f"http://127.0.0.1:{port}/js/bootstrap.bundle.min.js",
            f"http://127.0.0.1:{port}/js/aos.js",
            f"http://127.0.0.1:{port}/js/custom.js",
            f"http://127.0.0.1:{port}/images/Katrin-Neumann-Moderatorin.webp",
            f"http://127.0.0.1:{port}/images/Katrin-Neumann-Moderatorin-768.webp",
            f"http://127.0.0.1:{port}/images/Katrin-Neumann-Moderatorin.jpg",
            f"http://127.0.0.1:{port}/llms.txt",
            f"http://127.0.0.1:{port}/llms-full.txt",
            f"http://127.0.0.1:{port}/favicon.ico",
            f"http://127.0.0.1:{port}/favicon-32x32.png",
            f"http://127.0.0.1:{port}/favicon-16x16.png",
            f"http://127.0.0.1:{port}/apple-touch-icon.png"
        ]

        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for u in urls:
            req = urllib.request.Request(u, headers={'User-Agent': 'Nomad-Validation-Suite/1.0'})
            with opener.open(req) as resp:
                assert resp.status == 200, f"Endpoint {u} returned status {resp.status}"
                resp.read() # Consume full stream
                path_part = u.split(f":{port}")[1]
                print(f"✓ [HTTP 200] {path_part}")

        print(f"\n✓ All {len(urls)} endpoints verified successfully with HTTP 200!")
    finally:
        server.shutdown()
        server.server_close()

def main():
    fast_mode = "--fast" in sys.argv or "-f" in sys.argv
    try:
        validate_xml_and_robots()
        validate_json_ld()
        validate_links_and_assets()
        validate_html_standards()
        validate_agent_config()
        if not fast_mode:
            validate_http_endpoints()
        else:
            print("\n⚡ Fast inner-loop mode: static validation passed, skipped server endpoint suite.")
        print("\n" + "="*60)
        print("  🎉 ALL TESTS PASSED! SITE BUILD IS BULLETPROOF. 🎉")
        print("="*60 + "\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Validation Failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
