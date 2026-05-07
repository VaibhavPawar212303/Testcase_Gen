from abc import ABC, abstractmethod

class BaseConnector(ABC):
    @abstractmethod
    async def fetch_data(self, ticket_id: str) -> dict:
        """All connectors must implement this method"""
        pass
