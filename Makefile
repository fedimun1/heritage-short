PY ?= python3

.PHONY: film validate offline clean

# One command: validate -> narration -> keyframes -> shots -> music -> assemble.
# Uses live models when keys are set (see .env.example), local fallbacks otherwise.
film:
	$(PY) -m pipeline.validate
	$(PY) -m pipeline.narration
	$(PY) -m pipeline.keyframes
	$(PY) -m pipeline.shots
	$(PY) -m pipeline.music
	$(PY) -m pipeline.assemble

validate:
	$(PY) -m pipeline.validate

# Force no network calls at all.
offline:
	OFFLINE=1 $(MAKE) film

clean:
	rm -rf outputs
