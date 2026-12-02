# Clipstral_index_contents

Indexeur multimodal de contenu NAS (photos, vidéos, musique) avec [Clipstral](https://mistral.ai) via LiteLLM, pgvector pour le stockage, et déduplication par similarité d'embeddings.

## Architecture

```
NAS (/data, monté read-only)
   │
   ▼
┌──────────────────────────┐     embeddings      ┌─────────────┐
│ clipstral-indexer (podman)│ ──────────────────► │ LiteLLM     │ ──► llama.cpp (Clipstral)
│  - scan incrémental       │                     └─────────────┘
│  - keyframes ffmpeg       │     transcription     ┌─────────────┐
│  - transcription audio    │ ──────────────────► │ Wyoming     │ ──► speaches (Whisper)
│  - API FastAPI            │                       └─────────────┘
└──────────┬───────────────┘
           ▼ pgvector (3 tables + HNSW cosinus)
      photos / videos / music
           ▲
      n8n (workflows : scan, recherche, dédup)
```

## Prérequis

- Podman + podman-compose
- Un NAS monté sur l'hôte (NFS/SMB/SSHFS...) — chemin passé via `NAS_MOUNT`
- LiteLLM exposé avec Clipstral (`/v1/embeddings`)
- Wyoming OpenAI (speaches) pour la transcription (`/v1/audio/transcriptions`)
- PostgreSQL avec extension pgvector

## Configuration

Copier `.env.example` en `.env` et renseigner :

| Variable | Description |
|---|---|
| `NAS_MOUNT` | Chemin du montage NAS sur l'hôte |
| `DATABASE_URL` | Connexion pgvector |
| `LITELLM_API_BASE` / `LITELLM_API_KEY` | Endpoint LiteLLM |
| `EMBEDDING_MODEL` | Nom du modèle Clipstral côté LiteLLM |
| `EMBEDDING_DIM` | Dimension des vecteurs (doit correspondre au schéma SQL) |
| `WYOMING_OPENAI_URL` | Endpoint Wyoming OpenAI (speaches) |
| `WHISPER_MODEL` | Modèle Whisper demandé à Wyoming |
| `AUDIO_CHUNK_SECONDS` | Durée max par chunk audio envoyé à Wyoming (0 = désactivé, défaut 600s) |
| `AUDIO_CHUNK_OVERLAP` | Chevauchement entre chunks en secondes (évite de couper un mot) |
| `DEDUP_THRESHOLD` | Seuil de similarité cosinus (0.97 = quasi-doublons) |
| `KEYFRAMES_PER_VIDEO` | Nombre de keyframes extraites par vidéo |

## Déploiement

```bash
cp .env.example .env
# éditer .env
podman-compose up -d --build
```

## Utilisation

API HTTP (consommée par n8n) :

```bash
curl -X POST http://localhost:8080/scan                      # scan incrémental de /data
curl -X POST http://localhost:8080/search/photos -H 'Content-Type: application/json' \
     -d '{"q": "chien sur la plage au coucher du soleil", "limit": 10}'
curl -X POST http://localhost:8080/dedup/photos              # marque les quasi-doublons
curl http://localhost:8080/stats/videos
```

CLI dans le conteneur :

```bash
podman exec clipstral-indexer python -m nas_indexer.cli scan
podman exec clipstral-indexer python -m nas_indexer.cli dedup-music
```

## Schéma pgvector

Une table par type de média (`photos`, `videos`, `music`) : `path` (unique), `size`, `mtime`, `metadata` (jsonb, inclut la transcription Whisper), `embedding vector(1024)`, `duplicate_of`, index HNSW `vector_cosine_ops`.

Le scan est incrémental : un fichier est réindexé uniquement si `path`/`size`/`mtime` changent.

## Notes

- La déduplication repose sur la similarité cosinus des embeddings (pas de hash de fichier), donc robuste aux fichiers tronqués ou renommés.
- Les films sont indexés via keyframes (embedding image moyen) + transcription audio ; la musique via sa transcription.
- Les fichiers audio/vidéo longs sont découpés en chunks (`AUDIO_CHUNK_SECONDS`, 16 kHz mono via ffmpeg) transcrits un par un puis recollés — évite les timeouts/limites de Wyoming sur les films.
- Le conteneur n'a pas besoin de GPU : embeddings et transcription sont délégués à LiteLLM et Wyoming.
