def verified_quotes(results, choices):
    index = {str(row["chunk_id"]): row for row in results}
    sources = []
    seen = set()
    for choice in choices:
        if not isinstance(choice, dict):
            continue
        identifier, quote = choice.get("id"), choice.get("quote")
        if not isinstance(identifier, str) or not isinstance(quote, str):
            continue
        row = index.get(identifier)
        if row and 20 <= len(quote) <= 650 and quote in row["content"] and quote not in seen:
            sources.append({
                "chunk_id": row["chunk_id"], "document_id": row["document_id"],
                "title": row["title"], "page": row["page"], "quote": quote,
            })
            seen.add(quote)
    return sources
