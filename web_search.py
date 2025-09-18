#!/usr/bin/env python3
"""
Веб-поиск для RAG системы
"""

import httpx
import asyncio
from typing import List, Dict
import json
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class WebSearchTool:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def search_duckduckgo(self, query: str, max_results: int = 3) -> List[Dict]:
        """Поиск через DuckDuckGo (без API ключа)"""
        try:
            # DuckDuckGo Instant Answer API
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1"
            }
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            results = []
            
            # Основной ответ
            if data.get("Abstract"):
                results.append({
                    "title": data.get("Heading", "DuckDuckGo"),
                    "content": data["Abstract"],
                    "url": data.get("AbstractURL", ""),
                    "source": "duckduckgo"
                })
            
            # Связанные темы
            for topic in data.get("RelatedTopics", [])[:max_results-len(results)]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "title": topic.get("FirstURL", "").split("/")[-1].replace("_", " "),
                        "content": topic["Text"],
                        "url": topic.get("FirstURL", ""),
                        "source": "duckduckgo"
                    })
            
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"Ошибка поиска DuckDuckGo: {e}")
            return []
    
    async def search_wikipedia(self, query: str, max_results: int = 2) -> List[Dict]:
        """Поиск в Wikipedia"""
        try:
            # Wikipedia API
            url = "https://ru.wikipedia.org/api/rest_v1/page/summary/" + query.replace(" ", "_")
            
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                
                return [{
                    "title": data.get("title", "Wikipedia"),
                    "content": data.get("extract", ""),
                    "url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
                    "source": "wikipedia"
                }]
            
            return []
            
        except Exception as e:
            logger.error(f"Ошибка поиска Wikipedia: {e}")
            return []
    
    async def search_web(self, query: str) -> List[Dict]:
        """Комбинированный веб-поиск"""
        results = []
        
        # Поиск в разных источниках параллельно
        tasks = [
            self.search_duckduckgo(query, 2),
            self.search_wikipedia(query, 1)
        ]
        
        search_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in search_results:
            if isinstance(result, list):
                results.extend(result)
        
        return results[:5]  # Максимум 5 результатов
    
    async def close(self):
        await self.client.aclose()

# Глобальный экземпляр
web_search = WebSearchTool()

async def test_search():
    """Тест веб-поиска"""
    results = await web_search.search_web("курс доллара сегодня")
    for result in results:
        print(f"📄 {result['title']}")
        print(f"🔗 {result['url']}")
        print(f"📝 {result['content'][:200]}...")
        print()

if __name__ == "__main__":
    asyncio.run(test_search())