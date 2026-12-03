# Retrieval notes: where search works and where it fails

Settings used unless noted: hybrid search, chunk size 200, overlap 40, 5 results, source "all".

"Good result" means result 1 or 2 contains the answer.

| # | Question | Good result? | What happened | Likely reason |
|---|----------|--------------|---------------|---------------|
| 1 | How does Kafka split data? | No | Results 1 and 2 describe servers and clients. The answer (topics are partitioned) is at result 4. | The question says "split", the text says "partitioned". Chunks about Kafka in general rank higher. |
| 2 | What is an RDD? | No | Results 1 and 2 are about persistence and operations. The definition ("resilient distributed dataset") is at result 3. | Many chunks mention RDDs often, so the short defining passage has to compete with them. |
| 3 | How can I tune Spark memory? | Partly | Result 1 starts in the middle of garbage collection tuning. Result 2 is the introduction to memory tuning. | A broad question with many relevant chunks. The best overview is not ranked first. |
| 4 | What does spark.memory.fraction do? | Yes | Result 1 explains it, including the default of 0.6. | The exact setting name appears in the text. |
| 5 | Who founded Databricks? | Yes | Result 1 lists the founders. | The wording of the question matches the text ("was founded by"). |
| 6 | How do I create a Delta table? | No (expected) | Results 1 and 2 are about Databricks products and only mention Delta Lake. | No page in the data explains how to create a Delta table. |
| 7 | How do I cook rice? | No (expected) | Five unrelated Kafka and Spark chunks are returned. | Vector search always returns the nearest chunks, however far away. There is no minimum score. |

Score for the 5 questions the data can answer: 2 good, 1 partly, 2 not in the top 2. In all five, the answer or part of it appeared in the top 5.

## Method comparison

Position of the first result that answers the question.

| Question | keyword | vector | hybrid |
|----------|---------|--------|--------|
| What does spark.memory.fraction do? | 2 | 1 | 1 |
| What is a topic? | 1 | 1 | 1 |

For the first question, keyword search put an unrelated Kafka chunk on top. The likely cause is that common words such as "what", "does" and "do" are not removed, so they match the Kafka heading "What does that mean?".

## What to improve

- Remove common words (stop words) before keyword search, then repeat the comparison.
- Add pages: more Kafka documentation (partitions, consumer groups) and Delta Lake documentation.
- Add a minimum similarity score, or have the LLM answer "I don't know", for questions like number 7.
- Try reranking the top 20 results, which may help questions 1 and 2.
- Measure all six chunk settings with recall@k on 15 questions. These notes cover only 200/40.

## Limits of these notes

Seven questions with one chunk setting are too few to draw firm conclusions. "Good result" is a human judgement, and the reasons above are likely explanations that have not been tested.
