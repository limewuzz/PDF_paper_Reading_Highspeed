#!/usr/bin/env python3
"""
Daily paper discovery script.
Searches, filters, and appends papers to daily-papers.md document.
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_search import search_arxiv, filter_and_rank_papers


DEFAULT_DOC_PATH = os.path.expanduser("~/.openclaw/workspace/papers/daily-papers.md")


def extract_existing_ids(doc_path: str) -> tuple[list[str], list[str]]:
    """Extract arXiv IDs and titles from existing document."""
    arxiv_ids = []
    titles = []
    
    if not os.path.exists(doc_path):
        return arxiv_ids, titles
    
    try:
        with open(doc_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract arXiv IDs
        arxiv_ids = re.findall(r'arXiv:([\d.]+)', content)
        
        # Extract titles from "### N. Title" pattern
        titles = re.findall(r'### \d+\.\s*(.+?)\n', content)
        
    except Exception as e:
        print(f"Warning: Could not read existing document: {e}")
    
    return arxiv_ids, titles


def format_paper_entry(paper: dict, index: int) -> str:
    """Format a single paper entry for the document."""
    authors = paper.get("authors", [])
    if len(authors) > 3:
        author_str = ", ".join(authors[:3]) + ", et al."
    else:
        author_str = ", ".join(authors)
    
    arxiv_id = paper.get("arxiv_id", "")
    arxiv_url = paper.get("arxiv_url", "")
    pdf_url = paper.get("pdf_url", "")
    
    # Use arxiv_url if available, otherwise construct it
    if not arxiv_url and arxiv_id:
        arxiv_url = f"https://arxiv.org/abs/{arxiv_id}"
    
    lines = [
        f"### {index}. {paper.get('title', 'Unknown')}",
        f"- **作者**：{author_str}",
        f"- **来源**：arXiv:{arxiv_id}",
        f"- **链接**：{arxiv_url}",
    ]
    
    if pdf_url:
        lines.append(f"- **PDF**：{pdf_url}")
    
    lines.append(f"- **发布日期**：{paper.get('published', '')}")
    
    # Heat score info
    heat_score = paper.get("heat_score", 0)
    lines.append(f"- **热度评分**：{heat_score:.1f}")
    
    # Summary
    summary = paper.get("summary", "")
    if summary:
        # Truncate to 2 sentences
        sentences = re.split(r'(?<=[.!?])\s+', summary.strip())
        brief_summary = " ".join(sentences[:2])
        lines.append(f"- **核心贡献**：{brief_summary}")
    
    lines.append(f"- **状态**：待读")
    lines.append("")
    
    return "\n".join(lines)


def append_to_document(doc_path: str, papers: list, dry_run: bool = False) -> str:
    """Append new papers to the document."""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Build new section
    lines = [
        f"## {today} 推荐\n",
        f"本次发现 {len(papers)} 篇新论文\n",
    ]
    
    for i, paper in enumerate(papers, 1):
        lines.append(format_paper_entry(paper, i))
    
    new_section = "\n".join(lines)
    
    if dry_run:
        print("=== DRY RUN ===")
        print(new_section)
        print("=== END ===")
        return new_section
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(doc_path), exist_ok=True)
    
    if os.path.exists(doc_path):
        with open(doc_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Insert new section after the header
        # Find first "## " to insert before it
        match = re.search(r'\n## \d{4}-\d{2}-\d{2}', content)
        if match:
            insert_pos = match.start()
            new_content = content[:insert_pos] + "\n" + new_section + "\n" + content[insert_pos:]
        else:
            # Append at the end
            new_content = content + "\n" + new_section
        
        with open(doc_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
    else:
        # Create new document
        header = f"""# 每日论文追踪

> 自动生成的AI/大模型/深度学习论文推荐列表
> 生成时间：每日更新
> 来源：arXiv、社交媒体、学术平台
> 记录规则：优先高热度、高引用、顶级机构论文

---

"""
        with open(doc_path, 'w', encoding='utf-8') as f:
            f.write(header + new_section)
    
    print(f"Appended {len(papers)} papers to {doc_path}")
    return new_section


def main():
    parser = argparse.ArgumentParser(description="Daily paper discovery")
    parser.add_argument("--output", "-o", default=DEFAULT_DOC_PATH, 
                        help="Output document path")
    parser.add_argument("--count", "-n", type=int, default=5,
                        help="Number of papers to recommend")
    parser.add_argument("--days-back", "-d", type=int, default=7,
                        help="Search papers from last N days")
    parser.add_argument("--sources", "-s", default="arxiv",
                        help="Sources to search (comma-separated)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Dry run without writing to file")
    parser.add_argument("--query", "-q", default="large language model",
                        help="Search query")
    
    args = parser.parse_args()
    
    print(f"=== Daily Paper Discovery ===")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d')}")
    print(f"Searching for: {args.query}")
    print(f"Sources: {args.sources}")
    print()
    
    # Extract existing papers for deduplication
    existing_ids, existing_titles = extract_existing_ids(args.output)
    print(f"Found {len(existing_ids)} existing arXiv IDs in document")
    
    # Search papers
    all_papers = []
    
    if "arxiv" in args.sources:
        print("Searching arXiv...")
        arxiv_papers = search_arxiv(
            query=args.query,
            days_back=args.days_back,
            max_results=30
        )
        print(f"  Found {len(arxiv_papers)} papers on arXiv")
        all_papers.extend(arxiv_papers)
    
    # Add more sources here in the future
    
    if not all_papers:
        print("No papers found. Try adjusting query or days-back.")
        return
    
    # Filter and rank
    selected = filter_and_rank_papers(
        all_papers,
        count=args.count,
        existing_ids=existing_ids
    )
    
    print(f"Selected {len(selected)} papers after filtering")
    
    if not selected:
        print("No new papers to add (all duplicates or insufficient quality)")
        return
    
    # Append to document
    append_to_document(args.output, selected, dry_run=args.dry_run)
    
    print(f"\nDone! {len(selected)} new papers added.")


if __name__ == "__main__":
    main()
