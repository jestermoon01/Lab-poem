SHELL := /bin/bash
O := docker compose exec -T operator

up:      ; mkdir -p out && docker compose up -d --build
down:    ; docker compose down -v
reset:   ; docker compose down -v && rm -rf out && mkdir -p out
logs:    ; docker compose logs -f c2 dropbox victim1
beacons: ; @grep -c '"ev": "beacon"' out/c2.log || true
infect:  ; $(O) python exploit.py --target victim1
verify:  ; $(O) python -m pytest -q -p no:cacheprovider /lab/tests
verify1: ; $(O) python -m pytest -q -p no:cacheprovider /lab/tests/test_0$N_*.py
rotate:  ; $(O) python rotate.py --word glass
shell:   ; docker compose exec victim1 sh -c '~/.local/lib/libgcrypt --shell'
