# Tutorial: Keyword Ranking with `stdlib.ranking`

This tutorial demonstrates how to use Lateralus's standard library module `stdlib.ranking` to score and rank documents against a keyword query using pipeline operators.

## Overview

The `stdlib.ranking` module provides scoring functions (such as BM25 and TF-IDF) that integrate naturally into Lateralus data pipelines using the `|>` operator.

## Example Program

Save the following code as `rank_docs.lat`:

```lateralus
use stdlib.ranking::{score_document, RankQuery, RankingConfig}
use stdlib.io::{println}

fn main() {
    let query = RankQuery {
        keywords: ["lateralus", "pipeline", "language"]
    }

    let config = RankingConfig {
        algorithm: "bm25",
        k1: 1.2,
        b: 0.75
    }

    let docs = [
        { id: 1, text: "Lateralus is a pipeline-native programming language." },
        { id: 2, text: "Python and JavaScript are popular programming languages." },
        { id: 3, text: "Pipelines in Lateralus allow powerful data transformation." }
    ]

    let results = docs
        | map(doc => {
            let score = score_document(doc.text, query, config)
            { id: doc.id, score: score, text: doc.text }
        })
        | sort_by(r => r.score, descending: true)

    results | each(r => println("Doc #{r.id} (Score: {r.score}): {r.text}"))
}
```

## Running the Example

Execute the script using the Lateralus CLI:

```bash
lateralus run rank_docs.lat
```

## Expected Output

```text
Doc #1 (Score: 2.145): Lateralus is a pipeline-native programming language.
Doc #3 (Score: 1.082): Pipelines in Lateralus allow powerful data transformation.
Doc #2 (Score: 0.000): Python and JavaScript are popular programming languages.
```

Document #1 ranks highest because it contains multiple query keywords ("lateralus", "pipeline", "language"). Document #3 ranks second containing "pipeline", while Document #2 receives a zero score for containing none of the target keywords.