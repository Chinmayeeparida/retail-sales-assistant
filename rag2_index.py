import numpy as np
from sentence_transformers import SentenceTransformer

with open("insight_cards.txt", encoding="utf-8") as f:
    cards = f.read().split("\n")

model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
vectors = model.encode(cards)

np.save("card_vectors.npy", vectors)

print(vectors.shape)
print(vectors[0][:5])