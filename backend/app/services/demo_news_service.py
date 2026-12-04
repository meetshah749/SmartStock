"""Explicit development examples. Never fabricate reports attributed to real publishers."""


class NewsSentimentService:
    def get_stock_news(self, symbol):
        return [
            {
                "id": "explicit-demo-" + symbol.upper(),
                "title": "Development example: disclosure review",
                "publisher": "SmartStock development fixture",
                "published_at": "2024-10-04T00:00:00+00:00",
                "summary": "Synthetic example only. This does not describe an actual company announcement or evaluated sentiment.",
                "url": "https://example.com/development-fixture",
                "ticker_symbol": symbol.upper(),
                "category": "DEVELOPMENT",
                "sentiment": "NEUTRAL",
                "sentiment_score": 0,
                "is_demo": True,
                "data_status": "DEMONSTRATION",
            }
        ]

    def get_market_news(self, category=None):
        articles = self.get_stock_news("TATASTEEL")
        return articles if category is None or category.upper() == "DEVELOPMENT" else []


news_service = NewsSentimentService()
