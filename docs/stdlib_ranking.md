# stdlib.ranking Tutorial

This short tutorial demonstrates how to use the **`stdlib.ranking`** module in Lateralus
to rank a set of documents against a keyword query.

## What you’ll see

* Three small documents (plain‑text strings)
* A keyword query
* The ranking order produced by `stdlib.ranking.rank`

## Lateralus source

```lateralus
import stdlib.ranking

// Define three documents.
let doc1 = "The quick brown fox jumps over the lazy dog."
let doc2 = "Lorem ipsum dolor sit amet, consectetur adipiscing elit."
let doc3 = "Python is a popular programming language."

// Put them in a list.
let docs = [doc1, doc2, doc3]

// Define a keyword query.
let query = "programming language"

// Rank the documents.
let ranked = stdlib.ranking.rank(docs, query)

// Print the results.
println("Ranking order (best first):")
for i, doc in enumerate(ranked) {
    println(i + 1, ": ", doc)
}
```

## Running the example

1. Save the above code to a file, e.g. `ranking_example.ltl`.
2. Run it with the Lateralus CLI:

```sh
lateralus run ranking_example.ltl
```

You should see output similar to:

```
Ranking order (best first):
1 : Python is a popular programming language.
2 : The quick brown fox jumps over the lazy dog.
3 : Lorem ipsum dolor sit amet, consectetur adipiscing elit.
```

The ranking algorithm scores documents based on the presence and frequency of the
query terms. In this example, the third document contains both *programming* and
*language*, so it ranks highest.

## Experiment yourself

Try changing the `query` string or the document contents to see how the ranking
changes. The `stdlib.ranking` module also provides a `score` function if you need
raw scores instead of a sorted list.

```lateralus
let scores = stdlib.ranking.score(docs, query)
println("Raw scores:", scores)
```

Happy ranking!