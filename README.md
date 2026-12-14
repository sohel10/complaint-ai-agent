# Complaint agent (version 1)

A small question-answering system over the NHTSA vehicle complaint data (10,476 complaints). It answers counts and averages with pandas, abstains when the data can't answer, and returns text claims only when each claim passes a check.

![Pipeline](pipeline.svg)

## How it works

1. **Router (Haiku on AWS Bedrock).** Picks one operation from a fixed list. The model never does the math.
2. **Count or average.** pandas computes the answer from the CSV on your machine.
3. **Text search.** Finds complaints containing all the words in the search term, then Haiku writes claims, each with a complaint ID and an exact quote.
4. **Code gate.** Rejects a claim if it names a number, vehicle, or place that isn't in its quote.
5. **LLM judge.** Splits each claim into facts and checks each fact against its quote. A claim passes only if every fact is fully stated.
6. **Abstain.** If no claim passes, the system answers "Not in the documents."

## Files

- `model_router.py`: the router and its prompt.
- `supervisor.py`: runs the full pipeline for one question.
- `answer_text.py`: retrieval and claim writing.
- `verify_claims.py`: quote and number checks.
- `combined_check.py`: code gate plus judge, measured against hand labels.
- `heldout_set_v2.json`, `heldout_set_v3.json`, `text_heldout.json`: fixed test sets.

## Results (version 1, frozen)

| Test | Result |
|---|---|
| Router, held-out v3 (10 items) | 10/10 |
| Supervisor, text and count set (7 items) | 7/7 |
| Text held-out set (7 items) | 7/7 |
| Combined check, fresh set (47 claims, labeled before the run) | 35/47 agree |

On the fresh set, 17 claims were accepted. 15 were supported and 2 were not, so **88% of accepted claims were correct**. The system rejected 10 of the 25 supported claims, which means it gives up some correct answers to avoid wrong ones.

## Known limits

- The two wrong acceptances were causal claims ("because," "nearly caused") that the quote describes but doesn't state as cause.
- The strict standard rejects paraphrases, so coverage is lower than it could be.
- The fresh set is small and was labeled by one person.
- Any change to the prompt, gate, or judge needs a new test set labeled before the run.

## Next steps

- Add causal-word checks, and test them on a new set.
- Move the pipeline to AWS: S3 for data, a container, and EC2 with an IAM role instead of access keys.

## How to run

Install the dependencies:

pip install -r requirements.txt

Run the scripts in this order:

1. build_gold_set.py: builds the pandas baseline questions from the local CSV.
2. score_pandas_only.py: scores the pandas baseline (no AWS needed).
3. make_heldout_v3.py and make_text_heldout.py: write the local test sets. These files stay on your machine.
4. model_router.py: sends a question to Haiku on AWS Bedrock and prints the chosen operation. Requires AWS credentials.
5. supervisor.py: answers a full question. Text questions pass through the claim checks.
6. test_supervisor.py and test_text_heldout.py: run the tests. combined_check.py runs the claim judge.

Data files (*.csv, *.json) are not stored in this repository.

## Architecture

![Architecture](architecture.svg)

The architecture shows the production system on AWS: the app runs in a Docker container on EC2, reads data from S3, calls Haiku on Bedrock, and sends logs to CloudWatch. The server uses an IAM role instead of access keys.

![Pipeline](pipeline.svg)

