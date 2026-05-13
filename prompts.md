# Prompts Used

This file records prompt templates used for Lab24 implementation and reproducibility.

## RAG answer generation

System prompt: Vietnamese RAG assistant. Answer only from provided context. If the context is insufficient, say that the information was not found in the documents.

## Pairwise judge

Compare Answer A and Answer B for the same question using factual accuracy, relevance, grounding, and conciseness. Return JSON only with `winner` and `reason`.

## Absolute scoring judge

Score an answer on accuracy, relevance, conciseness, and helpfulness using a 1-5 scale. Return JSON only.

## Topic guard

Classify whether a question belongs to the allowed corpus topics: personal data protection, privacy law, data subject rights, cross-border transfer, Vietnamese tax/BCTC and the DHA Surfaces finance document.

## Output guard

Use Llama Guard through Groq where configured. The guard receives user input and assistant output and returns safe/unsafe.

## Synthetic testset generation

Generate Vietnamese RAG evaluation questions from corpus snippets with required evolution types: simple, reasoning, and multi-context. Return question, ground truth, context snippets, and evolution type.
