"""Optional vector store integration for semantic search."""
from typing import Optional, List, Dict, Any
import httpx
from sqlalchemy import select

from config import settings


class VectorStoreClient:
    """
    Client for optional remote vector store service.
    Supports generic REST API for vector operations.
    """

    def __init__(self):
        self.base_url: Optional[str] = None
        self.api_key: Optional[str] = None
        self.collection_name: str = "paperio"

    async def initialize(self) -> bool:
        """Initialize from database settings."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from db import Setting

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            result = session.query(Setting).filter(
                Setting.key == "vectorstore_config"
            ).first()

            if result and result.value:
                self.base_url = result.value.get("url")
                self.api_key = result.value.get("api_key")
                self.collection_name = result.value.get("collection_name", "paperio")
                return True

        # Fall back to env config
        if settings.vectorstore_url:
            self.base_url = settings.vectorstore_url
            return True

        return False

    @property
    def is_configured(self) -> bool:
        """Check if vector store is configured."""
        return self.base_url is not None

    async def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def add_document(
        self,
        doc_id: str,
        text: str,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Add a document to the vector store."""
        if not self.is_configured:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/collections/{self.collection_name}/points",
                    headers=await self._get_headers(),
                    json={
                        "points": [{
                            "id": doc_id,
                            "vector": embedding,
                            "payload": {
                                "text": text,
                                **(metadata or {})
                            }
                        }]
                    },
                    timeout=30.0
                )
                return response.status_code < 400
        except Exception as e:
            print(f"Error adding to vector store: {e}")
            return False

    async def search(
        self,
        query_embedding: List[float],
        limit: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        if not self.is_configured:
            return []

        try:
            async with httpx.AsyncClient() as client:
                body = {
                    "vector": query_embedding,
                    "limit": limit,
                    "with_payload": True
                }
                if filter_metadata:
                    body["filter"] = filter_metadata

                response = await client.post(
                    f"{self.base_url}/collections/{self.collection_name}/points/search",
                    headers=await self._get_headers(),
                    json=body,
                    timeout=30.0
                )

                if response.status_code < 400:
                    data = response.json()
                    return data.get("result", [])
        except Exception as e:
            print(f"Error searching vector store: {e}")

        return []

    async def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the vector store."""
        if not self.is_configured:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/collections/{self.collection_name}/points/delete",
                    headers=await self._get_headers(),
                    json={"points": [doc_id]},
                    timeout=30.0
                )
                return response.status_code < 400
        except Exception as e:
            print(f"Error deleting from vector store: {e}")
            return False


class EmbeddingClient:
    """
    Client for optional remote embedding service.
    """

    def __init__(self):
        self.base_url: Optional[str] = None
        self.api_key: Optional[str] = None
        self.model: Optional[str] = None

    async def initialize(self) -> bool:
        """Initialize from database settings."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from db import Setting

        engine = create_engine(f"sqlite:///{settings.sqlite_db}")
        Session = sessionmaker(bind=engine)

        with Session() as session:
            result = session.query(Setting).filter(
                Setting.key == "embedding_config"
            ).first()

            if result and result.value:
                self.base_url = result.value.get("url")
                self.api_key = result.value.get("api_key")
                self.model = result.value.get("model")
                return True

        # Fall back to env config
        if settings.embedding_service_url:
            self.base_url = settings.embedding_service_url
            return True

        return False

    @property
    def is_configured(self) -> bool:
        """Check if embedding service is configured."""
        return self.base_url is not None

    async def embed(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text."""
        if not self.is_configured:
            return None

        try:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            async with httpx.AsyncClient() as client:
                body = {"input": text}
                if self.model:
                    body["model"] = self.model

                response = await client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json=body,
                    timeout=30.0
                )

                if response.status_code < 400:
                    data = response.json()
                    # Handle different response formats
                    if "embedding" in data:
                        return data["embedding"]
                    elif "data" in data and len(data["data"]) > 0:
                        return data["data"][0].get("embedding")

        except Exception as e:
            print(f"Error generating embedding: {e}")

        return None

    async def embed_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts."""
        if not self.is_configured:
            return [None] * len(texts)

        try:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            async with httpx.AsyncClient() as client:
                body = {"input": texts}
                if self.model:
                    body["model"] = self.model

                response = await client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json=body,
                    timeout=60.0
                )

                if response.status_code < 400:
                    data = response.json()
                    if "data" in data:
                        return [d.get("embedding") for d in data["data"]]

        except Exception as e:
            print(f"Error generating embeddings: {e}")

        return [None] * len(texts)
