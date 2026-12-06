# R6 — локальный preflight и первый защищённый fixture

Статус: подготовка к локальному запуску, **не допуск внешней модели**.
Версии: контракты `3.0.1-spec`, демо `0.1.0-demo`, runtime
`0.2.0-trial`; `0.3.0-beta` — цель issue #49, не выпущен.

## 1. Предпосылки

Ubuntu/Linux, обычный пользователь (не root), Python 3.12+ с venv, Git,
Node 24 (как в CI), npm, Bubblewrap, /usr/bin/python3.
Для первоначальной установки зависимостей нужен интернет. Для fixture
API-ключи и GitHub credentials не нужны. Не меняйте sysctl/AppArmor и
не отключайте изоляцию для обхода отказа.

На Ubuntu 24.04 системные пакеты можно установить командой:
```sh
sudo apt-get install git python3 python3-venv bubblewrap
```
Ubuntu 24.04 на CI #287 с Bubblewrap 0.9.0 вернул
`RTM_NEWADDR: Operation not permitted`. Это реальный BLOCKED_HOST,
не ошибка, которую можно проигнорировать. Другой job того же прогона
на ubuntu-latest (образ Ubuntu 26.04) прошёл оба реальных Bubblewrap
fixture. Local-trial CI использует ту же runner family, не меняет
политики ядра и не заменяет sandbox seam. Это не гарантия для локального
Ubuntu 24.04: проверка профиля обязательна на конкретном хосте.

Node 24/npm установите отдельно из доверенного источника; проверьте
`node --version`, `npm --version`, `python3 --version`.

В существующей рабочей копии сначала сохраните незакоммиченные изменения.
Никаких reset --hard, clean -fdx, удаления .runtime или прежних trial.
Используйте чистую отдельную копию проверенной ревизии.

## 2. Preflight без внешних вызовов моделей

Единая команда установки и проверки (без сохранённого trial):

```sh
python3 tools/local_trial.py --install
```

Для установки, полного preflight и одного свежего защищённого fixture с сохранением артефактов:

```sh
python3 tools/local_trial.py --install --run-fixture
```

CLI не принимает модель, provider или существующий state. При любой ошибке останавливается; повторный запуск создаёт новый trial, но не разрешён до анализа предыдущего HOLD. Ручной эквивалент для диагностики:

Из корня проверенной копии:
```sh
git status --short
git rev-parse HEAD
python3 tools/verify_manifest.py --strict-tracked
python3 tools/prepare_trials.py --install --verify
.venv-demo/bin/python -m harness.readiness --mode execution
.venv-demo/bin/python -m harness.isolation --probe
```

Не продолжать, если любая команда завершилась ненулевым кодом.
Отчёт .runtime/trial-readiness.json — приватный, не коммитить.
Python suite обязан завершиться без пропусков, включая реальный
параллельный workflow. Проверяются SDK 2.4.1, Bun 1.4.4, native ledger,
синтетический HTTP fixture, host fixture с реальным Bubblewrap и полное покрытие Git-tracked файлов manifest.
READY_FOR_FIXTURE_NOT_CERTIFIED и READY_FOR_TRIALS_NOT_CERTIFIED не
означают разрешение внешней модели. Не использовать Console или
attached-provider профили на этом этапе.

## 3. Один свежий локальный runtime fixture

Только после успешного preflight. Команды запускают настоящий runtime
с синтетическим исполнителем, не live inference. Не повторять их на
существующем state.

```sh
umask 077
trial="$(mktemp -d "${TMPDIR:-/tmp}/potato-r6.XXXXXXXX")/trial"
.venv-demo/bin/python tools/create_trial.py --directory "$trial" --adapter opencode-v2-fixture &&
.venv-demo/bin/python -m harness.runtime init --config "$trial/config.json" --state "$trial/state" &&
.venv-demo/bin/python -m harness.runtime run --state "$trial/state"
```

Затем отдельно:
```sh
.venv-demo/bin/python -m harness.runtime status --state "$trial/state"
.venv-demo/bin/python -m tools.trial_diagnostics --state "$trial/state"
```

Ожидается DONE, свежий target commit, проверенные evidence и result,
отозванный grant, отсутствие unresolved effects. При HOLD/BLOCKED
остановиться, сохранить trial/state и локальные артефакты, не повторять
dispatch. Не публиковать сырые prompts, конфиги, state или ключи.
См. docs/trials/2026-11-06-RUNBOOK.md (раздел восстановления).

## 4. Что остаётся заблокировано

* Security review #47/#52, актуализация #15 и подтверждение branch protection.
* Перенос только проверенных изменений из transfer/owner-trial-preparation;
  экспериментальная owner-authorized политика и сжатый transfer-артефакт
  не должны попадать в main без отдельного review.
* Независимая проверка provider egress/accounting, reconciliation исторических
  UNKNOWN, отдельная авторизация реальной модели, реальные E2E-артефакты.
* Clean Ubuntu install и beta release acceptance в issue #49.

Локальный fixture — следующий практический этап. Ни один результат
preflight не выдаёт grant на внешний запрос, merge или deployment.

## 5. Подготовка к OpenRouter (без отправки prompt)

После успешного локального fixture запустите в обычной отдельной сессии
OpenCode 2.4.1 сервер, доступный только на `127.0.0.1:4096`, с настроенными
оператором учётными данными OpenRouter. Не сохраняйте ключи в Git или
trial config. Из корня Harness выполните только диагностическое чтение:

```sh
integrations/opencode-v2/node_modules/.bin/bun \
  integrations/opencode-v2/src/attached-server-probe.mjs
```

При Basic auth передайте пароль локального сервера через
`POTATO_OPENCODE_PASSWORD` в окружении, не ключ OpenRouter. Выберите
точный канонический `openrouter/<vendor>/<model>:free` из результатов
с явной нулевой ценой. Не используйте автоматический router или fallback.
Команды `attached-policy-profile.mjs prepare` и `check` для отдельного
нового private Location описаны в integrations/opencode-v2/README.md.
Они проверяют только deny-dispatch snapshot и не разрешают запуск модели.
Если получен HOLD, остановитесь и сохраните безопасные диагностические
данные. Не меняйте глобальную политику, не очищайте исторические UNKNOWN,
не отправляйте Harness prompts в обычную Build-сессию. Live-admission
остается отдельным gate, даже когда каталог и fixture дают PASS.
