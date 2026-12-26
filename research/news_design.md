# Timestamped India News Collection Design

## Article/entity record

- news_id
- headline
- url
- publisher
- publication_timestamp
- collection_timestamp
- source_fetched_at
- company_name
- instrument_id
- ticker_at_time
- exchange
- event_category
- sentiment
- extracted_entities
- evidence_excerpt
- original_metadata
- content_hash
- rights/retention_status

Store short excerpts and metadata unless licensing permits full text. Preserve raw source metadata and fetched snapshots when technically/legally possible.

## Point-in-time rule

Publication timestamp must be distinguished from event time, report period, collection time and revision time. Historical simulations may use a source only after its actual availability timestamp. Today's collected articles must not populate historical backtests.

## Archival limitation

Do not claim historical news strategy performance until provider archives, coverage, corrections, timezone handling and paywall/restrictions are verified. A historical-news-negative result or unavailable archive is preferable to fabricated point-in-time coverage.

## Initial event categories

earnings/result, guidance, management change, corporate action, regulatory, government policy, macro, sector, litigation, order/contract, capital raise and material transaction.
