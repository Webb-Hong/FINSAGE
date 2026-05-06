"""
Financial news scraper.
Sources: Yahoo Finance RSS, Reuters, Bloomberg (public), CNBC, MoneyDJ (Taiwan)
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

from config.settings import settings
from src.utils.logger import logger


@dataclass
class NewsArticle:
    title: str
    url: str
    source: str
    published_at: Optional[datetime]
    summary: str
    full_text: str = ""
    ticker: Optional[str] = None


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def _parse_date(date_str: str) -> Optional[datetime]:
    formats = [
        "%a, %d %b %Y %H:%M:%S %z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d %H:%M:%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None


def fetch_yahoo_rss(ticker: str, max_articles: int = None) -> list[NewsArticle]:
    max_articles = max_articles or settings.NEWS_MAX_ARTICLES
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote(ticker)}&region=US&lang=en-US"
    articles: list[NewsArticle] = []
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "xml")
        for item in soup.find_all("item")[:max_articles]:
            articles.append(NewsArticle(
                title=item.find("title").get_text(strip=True) if item.find("title") else "",
                url=item.find("link").get_text(strip=True) if item.find("link") else "",
                source="Yahoo Finance",
                published_at=_parse_date(item.find("pubDate").get_text() if item.find("pubDate") else ""),
                summary=BeautifulSoup(
                    item.find("description").get_text() if item.find("description") else "", "html.parser"
                ).get_text(strip=True)[:500],
                ticker=ticker,
            ))
    except Exception as e:
        logger.warning(f"Yahoo RSS failed for {ticker}: {e}")
    return articles


def fetch_moneydj_news(ticker: str, max_articles: int = None) -> list[NewsArticle]:
    """Fetch news from MoneyDJ for Taiwan stocks (e.g., ticker='2330')."""
    max_articles = max_articles or settings.NEWS_MAX_ARTICLES
    tw_ticker = ticker.replace(".TW", "").replace(".TWO", "")
    url = f"https://www.moneydj.com/KDAN/StockSearchNews.djhtm?a={tw_ticker}"
    articles: list[NewsArticle] = []
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = soup.select("table.datalist tr")[1:max_articles + 1]
        for row in rows:
            cols = row.find_all("td")
            if len(cols) < 3:
                continue
            link_tag = cols[1].find("a")
            if not link_tag:
                continue
            articles.append(NewsArticle(
                title=link_tag.get_text(strip=True),
                url="https://www.moneydj.com" + link_tag.get("href", ""),
                source="MoneyDJ",
                published_at=_parse_date(cols[0].get_text(strip=True)),
                summary=cols[2].get_text(strip=True)[:300] if len(cols) > 2 else "",
                ticker=ticker,
            ))
    except Exception as e:
        logger.warning(f"MoneyDJ fetch failed for {ticker}: {e}")
    return articles


def fetch_article_text(url: str) -> str:
    """Best-effort extraction of article body text."""
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        paragraphs = soup.find_all("p")
        text = " ".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 40)
        return text[:3000]
    except Exception as e:
        logger.debug(f"Article text fetch failed {url}: {e}")
        return ""


def fetch_news_for_ticker(
    ticker: str,
    max_articles: int = None,
    fetch_full_text: bool = False,
) -> list[NewsArticle]:
    max_articles = max_articles or settings.NEWS_MAX_ARTICLES
    articles: list[NewsArticle] = []

    is_taiwan = ticker.endswith(".TW") or ticker.endswith(".TWO")
    if is_taiwan:
        articles += fetch_moneydj_news(ticker, max_articles)
    articles += fetch_yahoo_rss(ticker, max_articles)

    seen_titles: set[str] = set()
    unique = []
    for a in articles:
        if a.title not in seen_titles:
            seen_titles.add(a.title)
            unique.append(a)

    unique = unique[:max_articles]

    if fetch_full_text:
        for article in unique:
            if not article.full_text:
                article.full_text = fetch_article_text(article.url)
                time.sleep(0.5)

    return unique


def articles_to_text(articles: list[NewsArticle]) -> str:
    parts = []
    for i, a in enumerate(articles, 1):
        date_str = a.published_at.strftime("%Y-%m-%d") if a.published_at else "未知"
        parts.append(
            f"[{i}] {a.title}\n"
            f"    來源: {a.source} | 日期: {date_str}\n"
            f"    摘要: {a.summary}\n"
        )
    return "\n".join(parts)
