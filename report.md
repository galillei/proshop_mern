# M2 - Report

## IDE

- Primary: Claude code

## Rules diff

- Added `Key Patterns`, however I haven't worked yet with this stack, so I totally relied on Claude code recommendation. 
- Controller comments
- Async error handling
- Redux action shape
- Adding npm install
- Secrets & Env Safety

### Start project
![img.png](img.png)
I was able to run project on my local machine.

### Fixing issues

https://github.com/galillei/proshop_mern/commit/c48abc247434f8b1ea79e73d54b5130454f07cea
https://github.com/galillei/proshop_mern/commit/c48abc247434f8b1ea79e73d54b5130454f07cea

## M3

### Feature flags MCP

**Задача:** проверить статус фичи `search_v2`, при необходимости перевести в `Testing`, установить трафик 25%, подтвердить итоговое состояние.

---

#### Шаг 1 — `get_feature_info`

**Tool call:** `mcp__feature-flags__get_feature_info`

```json
{ "feature_name": "search_v2" }
```

**Ответ MCP:**

```json
{
  "feature_id": "search_v2",
  "name": "New Search Algorithm",
  "status": "Testing",
  "traffic_percentage": 15,
  "last_modified": "2026-03-10",
  "depends_on": []
}
```

**Вывод:** фича уже находилась в статусе `Testing` (не `Disabled`), поэтому смена статуса не потребовалась.

---

#### Шаг 2 — `adjust_traffic_rollout`

**Tool call:** `mcp__feature-flags__adjust_traffic_rollout`

```json
{ "feature_name": "search_v2", "percentage": 25 }
```

**Ответ MCP:**

```json
{
  "feature_id": "search_v2",
  "name": "New Search Algorithm",
  "status": "Testing",
  "traffic_percentage": 25,
  "last_modified": "2026-05-13",
  "hint": null
}
```

**Вывод:** трафик успешно изменён с 15% → 25%.

---

#### Шаг 3 — `get_feature_info` (подтверждение)

**Tool call:** `mcp__feature-flags__get_feature_info`

```json
{ "feature_name": "search_v2" }
```

**Ответ MCP:**

```json
{
  "feature_id": "search_v2",
  "name": "New Search Algorithm",
  "status": "Testing",
  "traffic_percentage": 25,
  "last_modified": "2026-05-13",
  "depends_on": []
}
```

---

#### Итоговое состояние

| Поле               | Значение            |
|--------------------|---------------------|
| feature_id         | search_v2           |
| name               | New Search Algorithm|
| status             | Testing             |
| traffic_percentage | 25%                 |
| last_modified      | 2026-05-13          |
| depends_on         | (нет зависимостей)  |

## Chunking Pipeline

- **Output file:** `chunks.jsonl` (one JSON object per line)
- **Source:** `docs/project-data/` (47 markdown files from [Serg1kk/aidev-course-materials](https://github.com/Serg1kk/aidev-course-materials/tree/main/M3/project-data))
- **Chunk schema fields:** `text`, `chunk_id`, `source_file`, `file_path`, `title`, `parent_headings`, `keywords`, `summary`, `language`
- **Chunking script:** `chunker/chunk.py` — pure stdlib Python, no external deps
- **Total chunks:** 438
- **Languages detected:** en (373), ru (65)

## Reflection

В качестве vector store выбрал **pgvector** (PostgreSQL + расширение vector), поскольку уже работал с этим стеком и не хотел поднимать отдельный сервис вроде Qdrant или Weaviate — одним Docker-контейнером закрылась и БД, и хранилище векторов. Для эмбеддингов использовал **BGE-M3** через Ollama: модель мультиязычная, 1024-мерные векторы, работает локально без API-ключей. Ingestion-скрипт написан на **Python + psycopg2** с батч-обработкой и upsert по `chunk_id`, что позволяет безопасно перезапускать инкрементально.

Сложнее всего оказался **кросс-языковой retrieval**: запросы на русском через BGE-M3 давали poor recall по английским документам (score ~0.55 вместо ~0.72). Проблему решили авто-переводом запросов через deepseek-r1:8b — но модель нестабильна и вместо перевода иногда «отвечает» на вопрос. В итоге это работает как непреднамеренный HyDE (hypothetical document embedding), что парадоксально улучшает Q1, но ненадёжно в целом.

Второй неочевидной проблемой было то, что **keywords в метаданных не влияют на embedding** — поле хранится в БД, но поиск идёт только по вектору. Пришлось дополнительно prepend'ить title + keywords к тексту перед эмбеддингом (`_augment_for_embedding`), и переиндексировать все 438 чанков.

Если бы делал заново — взял бы **Qdrant** вместо pgvector: там есть нативный payload-фильтр, встроенный UI с визуализацией векторов, и не нужно возиться с `ivfflat`-индексом вручную. Также добавил бы **cross-encoder re-ranker** поверх top-20 результатов — сейчас Q1 возвращает `best-practices.md` на первом месте вместо `adr-001`, и только re-ranker надёжно решает эту проблему без ручных фильтров.
