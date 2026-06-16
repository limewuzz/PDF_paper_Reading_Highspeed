#!/usr/bin/env python3
"""
Paper fetcher utility for paper-deconstruction skill.
Supports arXiv HTML/PDF and local PDF files.
"""

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def detect_arxiv_id(url_or_id: str) -> str | None:
    """Extract arXiv ID from URL or raw ID string."""
    # Raw ID pattern: 2501.12948 or 2406.03816
    if re.match(r'^\d{4}\.\d{4,5}$', url_or_id):
        return url_or_id
    
    # URL patterns
    patterns = [
        r'arxiv\.org/abs/(\d{4}\.\d{4,5})',
        r'arxiv\.org/pdf/(\d{4}\.\d{4,5})',
        r'arxiv\.org/html/(\d{4}\.\d{4,5})',
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    return None


def fetch_arxiv_html(arxiv_id: str) -> dict:
    """Fetch arXiv paper via HTML version."""
    url = f"https://arxiv.org/html/{arxiv_id}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            html = response.read().decode('utf-8', errors='ignore')
        
        # Extract title
        title_match = re.search(r'<h1[^>]*class="[^"]*title[^"]*"[^>]*>(.*?)</h1>', html, re.DOTALL)
        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else "Unknown"
        
        # Extract authors
        authors = []
        author_matches = re.findall(r'<a[^>]*href="/search/[^"]*author[^"]*"[^>]*>(.*?)</a>', html)
        for author in author_matches:
            clean = re.sub(r'<[^>]+>', '', author).strip()
            if clean and clean not in authors:
                authors.append(clean)
        
        # Extract abstract
        abstract_match = re.search(r'<h2>Abstract</h2>\s*<div[^>]*>(.*?)</div>', html, re.DOTALL)
        if not abstract_match:
            abstract_match = re.search(r'<div[^>]*class="[^"]*abstract[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
        abstract = re.sub(r'<[^>]+>', '', abstract_match.group(1)).strip() if abstract_match else ""
        
        # Extract image URLs
        images = []
        img_matches = re.findall(r'<img[^>]*src="([^"]+)"[^>]*>', html)
        for img_url in img_matches:
            if img_url.startswith('http'):
                images.append(img_url)
            elif img_url.startswith('/'):
                images.append(f"https://arxiv.org{img_url}")
            else:
                images.append(f"https://arxiv.org/html/{arxiv_id}/{img_url}")
        
        # Also extract figure captions for context
        figures = []
        figure_matches = re.findall(r'<figure[^>]*>.*?<figcaption[^>]*>(.*?)</figcaption>.*?</figure>', html, re.DOTALL)
        for fig in figure_matches:
            clean = re.sub(r'<[^>]+>', '', fig).strip()
            if clean:
                figures.append(clean)
        
        return {
            "source": f"arXiv:{arxiv_id}",
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "images": images,
            "figure_captions": figures,
            "url": url,
            "success": True,
            "method": "html"
        }
    except Exception as e:
        return {"source": f"arXiv:{arxiv_id}", "success": False, "error": str(e), "method": "html"}


def fetch_arxiv_abs(arxiv_id: str) -> dict:
    """Fallback: fetch arXiv abstract page."""
    url = f"https://arxiv.org/abs/{arxiv_id}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            html = response.read().decode('utf-8', errors='ignore')
        
        title_match = re.search(r'<h1[^>]*class="[^"]*title[^"]*"[^>]*>(.*?)</h1>', html, re.DOTALL)
        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else "Unknown"
        
        abstract_match = re.search(r'<blockquote[^>]*class="[^"]*abstract[^"]*"[^>]*>(.*?)</blockquote>', html, re.DOTALL)
        abstract = re.sub(r'<[^>]+>', '', abstract_match.group(1)).strip() if abstract_match else ""
        
        authors = re.findall(r'<a[^>]*href="/search/[^"]*author[^"]*"[^>]*>(.*?)</a>', html)
        authors = [re.sub(r'<[^>]+>', '', a).strip() for a in authors]
        
        return {
            "source": f"arXiv:{arxiv_id}",
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "images": [],
            "figure_captions": [],
            "url": url,
            "success": True,
            "method": "abs"
        }
    except Exception as e:
        return {"source": f"arXiv:{arxiv_id}", "success": False, "error": str(e), "method": "abs"}


def process_pdf(pdf_path: str) -> dict:
    """Process local PDF file."""
    path = Path(pdf_path)
    if not path.exists():
        return {"source": pdf_path, "success": False, "error": "File not found"}
    
    return {
        "source": str(path.absolute()),
        "title": path.stem,
        "authors": [],
        "abstract": "",
        "images": [],
        "figure_captions": [],
        "success": True,
        "method": "pdf",
        "note": "PDF requires manual parsing via pdf tool"
    }


def main():
    parser = argparse.ArgumentParser(description="Fetch paper metadata and content")
    parser.add_argument("--url", help="Paper URL (arXiv or other)")
    parser.add_argument("--pdf", help="Local PDF file path")
    parser.add_argument("--output", "-o", default="-", help="Output file (default: stdout)")
    parser.add_argument("--id", help="arXiv ID directly")
    
    args = parser.parse_args()
    
    result = None
    
    if args.id:
        arxiv_id = args.id
        result = fetch_arxiv_html(arxiv_id)
        if not result["success"]:
            result = fetch_arxiv_abs(arxiv_id)
    
    elif args.url:
        arxiv_id = detect_arxiv_id(args.url)
        if arxiv_id:
            result = fetch_arxiv_html(arxiv_id)
            if not result["success"]:
                result = fetch_arxiv_abs(arxiv_id)
        else:
            result = {
                "source": args.url,
                "success": False,
                "error": "Non-arXiv URLs require manual fetching via web_fetch tool",
                "method": "url"
            }
    
    elif args.pdf:
        result = process_pdf(args.pdf)
    
    else:
        print("Error: Must provide --url, --pdf, or --id", file=sys.stderr)
        sys.exit(1)
    
    json_output = json.dumps(result, ensure_ascii=False, indent=2)
    
    if args.output == "-":
        print(json_output)
    else:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(json_output)
        print(f"Output written to {args.output}")


if __name__ == "__main__":
    main()
