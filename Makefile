Q ?= @

all: rename pngquant

pngquant:
	$(Q)files=$$(git ls-files --others --exclude-standard -z | grep -zE '\.png$$'); \
	if [ -n "$$files" ]; then \
		echo "$$files" | xargs -0 -n1 -P"$(shell nproc)" pngquant --force --ext .png; \
	fi

rename:
	$(Q)./rename.py
