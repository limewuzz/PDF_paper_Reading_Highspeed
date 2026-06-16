#!/usr/bin/env python3
"""
Paper search module for daily-paper-discovery skill.
Supports arXiv, social media, and institution sources.
Uses kimi_search integration for trending papers.
"""

import json
import re
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from typing import List, Dict, Optional


def search_arxiv(
    query: str = "large language model",
    days_back: int = 7,
    categories: List[str] = None,
    max_results: int = 20
) -> List[Dict]:
    """Search arXiv for recent papers."""
    if categories is None:
        categories = ["cs.AI", "cs.CL", "cs.LG", "cs.CV", "stat.ML"]
    
    # Build arXiv API query
    cat_query = " OR ".join([f"cat:{c}" for c in categories])
    date_from = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    
    # arXiv search API
    search_url = (
        f"http://export.arxiv.org/api/query?"
        f"search_query={urllib.parse.quote(f'{cat_query} AND {query}')}"
        f"&start=0&max_results={max_results}"
        f"&sortBy=submittedDate&sortOrder=descending"
    )
    
    try:
        with urllib.request.urlopen(search_url, timeout=30) as response:
            data = response.read().decode('utf-8', errors='ignore')
        
        papers = []
        # Parse Atom feed
        entries = re.findall(r'<entry>(.*?)</entry>', data, re.DOTALL)
        
        for entry in entries:
            # Extract title
            title_match = re.search(r'<title>(.*?)</title>', entry, re.DOTALL)
            title = title_match.group(1).strip() if title_match else "Unknown"
            title = re.sub(r'\n\s*', ' ', title)
            
            # Extract authors
            authors = re.findall(r'<name>(.*?)</name>', entry)
            
            # Extract ID
            id_match = re.search(r'<id>(.*?)</id>', entry)
            arxiv_url = id_match.group(1).strip() if id_match else ""
            # Extract arXiv ID from URL
            arxiv_id_match = re.search(r'arxiv\.org/abs/([\d.]+)', arxiv_url)
            arxiv_id = arxiv_id_match.group(1) if arxiv_id_match else ""
            
            # Extract published date
            date_match = re.search(r'<published>(.*?)</published>', entry)
            published = date_match.group(1).strip()[:10] if date_match else ""
            
            # Extract summary
            summary_match = re.search(r'<summary>(.*?)</summary>', entry, re.DOTALL)
            summary = summary_match.group(1).strip() if summary_match else ""
            
            # Extract links (PDF)
            links = re.findall(r'<link[^>]*href="([^"]+)"[^>]*>', entry)
            pdf_url = ""
            for link in links:
                if 'pdf' in link:
                    pdf_url = link
                    break
            
            papers.append({
                "title": title,
                "authors": authors,
                "arxiv_id": arxiv_id,
                "arxiv_url": arxiv_url,
                "pdf_url": pdf_url,
                "published": published,
                "summary": summary,
                "source": "arXiv",
                "heat_score": 0,  # Will be calculated later
                "trending_signals": {}
            })
        
        return papers
    
    except Exception as e:
        print(f"Error searching arXiv: {e}")
        return []


def search_trending_papers(
    search_tool: str = "kimi_search",
    max_results: int = 10
) -> List[Dict]:
    """
    Search for trending papers using web search.
    This is designed to be called by the AI agent using kimi_search tool.
    Returns search queries that the agent should execute.
    """
    # Define trending search queries
    queries = [
        "highly cited AI papers 2025 2026",
        "trending LLM papers Twitter Reddit",
        "most popular machine learning papers this week",
        "hot papers arXiv AI deep learning",
        "breakthrough AI research 2025 2026",
        "top cited papers neural networks 2025",
        "PapersWithCode trending AI",
        "Hacker News popular AI papers",
        "OpenAI Anthropic DeepMind latest papers",
        "AI research breakthroughs trending"
    ]
    
    # Return queries for the agent to execute
    return [{"query": q, "priority": i+1} for i, q in enumerate(queries)]


def search_social_trends(
    platform: str = "twitter",
    keywords: List[str] = None,
    days_back: int = 3
) -> Dict:
    """
    Generate search queries for social media trends.
    To be executed by the AI agent using kimi_search.
    """
    if keywords is None:
        keywords = ["LLM", "GPT", "transformer", "deep learning", "AI breakthrough"]
    
    queries = []
    
    if platform == "twitter" or platform == "x":
        queries = [
            f"site:twitter.com OR site:x.com {kw} paper 2025 2026"
            for kw in keywords
        ]
    elif platform == "reddit":
        queries = [
            f"site:reddit.com/r/MachineLearning {kw} 2025 2026"
            for kw in keywords
        ]
    elif platform == "hackernews":
        queries = [
            f"site:news.ycombinator.com AI paper {kw} 2025 2026"
            for kw in keywords
        ]
    
    return {"platform": platform, "queries": queries}


def search_institution_feeds(
    institutions: List[str] = None,
    days_back: int = 7
) -> List[Dict]:
    """
    Search for latest papers from top institutions.
    To be executed by the AI agent.
    """
    if institutions is None:
        institutions = [
            "OpenAI", "Anthropic", "DeepMind", "Google DeepMind",
            "Meta AI", "Google Research", "Microsoft Research",
            "Stanford AI Lab", "Berkeley AI Research", "MIT CSAIL"
        ]
    
    queries = [
        f"{inst} latest paper 2025 2026 arXiv"
        for inst in institutions
    ]
    
    return [{"query": q, "institution": inst} for q, inst in zip(queries, institutions)]


def calculate_heat_score(paper: Dict, search_results: List[Dict] = None) -> float:
    """
    Calculate heat score for a paper based on multiple factors.
    Incorporates search results from social media and academic platforms.
    """
    score = 0.0
    
    # Recency factor (newer = higher)
    try:
        published = datetime.strptime(paper.get("published", "2000-01-01"), "%Y-%m-%d")
        days_ago = (datetime.now() - published).days
        recency_score = max(0, 1.0 - days_ago / 30.0)  # Linear decay over 30 days
        score += recency_score * 30
    except:
        pass
    
    # Author prestige (top institutions)
    top_institutions = [
        "OpenAI", "Anthropic", "DeepMind", "Google", "Meta", "Microsoft",
        "Stanford", "MIT", "CMU", "Berkeley", "清华大学", "北京大学",
        "Tsinghua", "Peking University", "Google DeepMind", "FAIR"
    ]
    for author in paper.get("authors", []):
        for inst in top_institutions:
            if inst.lower() in author.lower():
                score += 15
                break
    
    # Has code (indicator of impact)
    if paper.get("has_code", False):
        score += 20
    
    # Social media mentions (from search results)
    if search_results:
        for result in search_results:
            title = paper.get("title", "").lower()
            # Check if paper appears in search results
            if title in result.get("text", "").lower():
                score += 25
            # Check for arXiv ID in search results
            arxiv_id = paper.get("arxiv_id", "")
            if arxiv_id and arxiv_id in result.get("text", ""):
                score += 30
    
    # Trending signals from explicit data
    trending = paper.get("trending_signals", {})
    score += trending.get("twitter_mentions", 0) * 3
    score += trending.get("reddit_upvotes", 0) * 0.5
    score += trending.get("hackernews_points", 0) * 0.5
    score += trending.get("citation_count", 0) * 0.1
    score += trending.get("paperswithcode_stars", 0) * 0.2
    
    return score


def filter_and_rank_papers(
    papers: List[Dict],
    count: int = 5,
    existing_ids: List[str] = None,
    search_results: List[Dict] = None
) -> List[Dict]:
    """Filter duplicates and rank papers by heat score."""
    if existing_ids is None:
        existing_ids = []
    
    # Remove duplicates by arXiv ID
    seen_ids = set(existing_ids)
    unique_papers = []
    
    for paper in papers:
        arxiv_id = paper.get("arxiv_id", "")
        if arxiv_id and arxiv_id in seen_ids:
            continue
        
        # Also check title similarity
        title = paper.get("title", "").lower()
        is_duplicate = False
        for existing_paper in unique_papers:
            if title == existing_paper.get("title", "").lower():
                is_duplicate = True
                break
        
        if not is_duplicate:
            paper["heat_score"] = calculate_heat_score(paper, search_results)
            unique_papers.append(paper)
            if arxiv_id:
                seen_ids.add(arxiv_id)
    
    # Sort by heat score (descending)
    ranked = sorted(unique_papers, key=lambda x: x["heat_score"], reverse=True)
    
    return ranked[:count]


if __name__ == "__main__":
    # Test
    papers = search_arxiv(query="large language model", max_results=5)
    for p in papers:
        print(f"{p['title'][:60]}... (Score: {p['heat_score']:.1f})")
