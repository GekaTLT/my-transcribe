.PHONY: run lint fix build installer install clean

run:
	python -m my_transcribe

lint:
	ruff check src/
	mypy

fix:
	ruff check --fix src/

# --- Сборка ---

build:
	pyinstaller build/transcribe.spec --noconfirm --distpath dist --workpath build/tmp

# Установщик: автоматически определяет платформу
installer: build
ifeq ($(shell uname),Darwin)
	python -m dmgbuild -s build/dmg_settings.py "MyTranscribe" dist/MyTranscribe.dmg
	@echo "Готово: dist/MyTranscribe.dmg"
else
	iscc build/windows_installer.iss
	@echo "Готово: dist/MyTranscribe_Setup.exe"
endif

install:
	pip install -e ".[dev]"

clean:
	rm -rf dist build/tmp *.egg-info src/*.egg-info
