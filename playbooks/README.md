# Frozen playbook

[`finqa_qwen3_8b.txt`](finqa_qwen3_8b.txt) is the three-bullet playbook saved by the historical ACE experiment. It is exported unchanged from `best_playbook_FULL_thesis.txt`; source and file hashes are in [`results/manifest.json`](../results/manifest.json).

To test whether its guidance transfers to a new context setting:

```bash
ace-finqa prepare-prompts --data-file data/finqa/dev.json --context-mode retrieved --top-k 5 --playbook playbooks/finqa_qwen3_8b.txt --output outputs/dev-playbook-prompts.json
```

Compare with the same prompt export without `--playbook`, holding the model revision, context mode and decoding settings fixed. Guidance is inserted as secondary hints; the source evidence and requested question determine which operation is appropriate. This prompt experiment uses `core-zero-shot-v1`; it is not a reproduction of historical FS-9 inference.
