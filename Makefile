Q ?= @

all: rename pngquant

pngquant:
	$(Q)files=$$(git ls-files --others --exclude-standard | grep -E '\.png$$'); \
	if [ -n "$$files" ]; then \
		echo "$$files" | xargs -n1 -P"$(shell nproc)" pngquant --force --ext .png; \
	fi

rename:
	$(Q)./rename.py
