# Danaco LEX: Architecture overview

The diagram shows the main parts of the product and the direction of requests. It omits hosts, addresses and implementation details.

```mermaid
flowchart LR
    U([User])
    C0["Source library<br/><small>acts, rulings, commentaries</small>"]
    C1["Database build<br/><small>segmentation, norms, vectors, indexes</small>"]
    C2["Query service<br/><small>search API and MCP bridges</small>"]
    C3["Website<br/><small>danaco-lex.pl</small>"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

| Part | Role |
|---|---|
| Source library | acts, rulings, commentaries |
| Database build | segmentation, norms, vectors, indexes |
| Query service | search API and MCP bridges |
| Website | danaco-lex.pl |
