# Sample runs

Generate a reference run over the sample knowledge base with:

```bash
python ask.py --batch data/questions.txt --out samples/answers.md
```

The output shows a cited answer for each in-scope question and an honest
"not found in the provided sources" refusal for the two out-of-scope ones.
