.PHONY: verify graph test

verify:
	bash scripts/award-verify.sh

graph:
	bash scripts/graph.sh

test:
	cd trace-lens && python3 -m pytest tests -q
