"""목록에 없는 단어를 Voyage로 임베딩한다. data/의 벡터와 같은 모델·input_type을 쓴다."""

import voyageai

from config import settings
from models import EMBEDDING_DIM


def embed_word(word: str) -> list[float]:
    client = voyageai.Client(api_key=settings.VOYAGE_API_KEY)
    result = client.embed([word], model=settings.VOYAGE_MODEL, input_type="document")
    vector = result.embeddings[0]
    if len(vector) != EMBEDDING_DIM:
        raise ValueError(f"벡터가 {EMBEDDING_DIM}차원이 아니다: {len(vector)}")
    return vector
