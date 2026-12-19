# Architecture

Streaming urllib fetch (64KB chunks, size cap) + TTL LRU cache + SSRF guard (private/loopback blocked), HTMLParser-based readability extraction, TF-IDF extractive summarization, lexicon sentiment, price/link/table/feed extraction, hash-based change watching with unified diffs, robots.txt checks. Zero dependencies.
