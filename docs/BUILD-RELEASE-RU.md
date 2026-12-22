# Сборка и выпуск UFC Помощь

Чеклист для повторяемой сборки Windows x64. Поведение сервера и ретранслятора не меняйте без отдельной проверки: клиент должен ходить на `help.ufcautodiag.com` с вшитым открытым ключом.

## Что нельзя класть в репозиторий

- закрытый ключ `id_ed25519` сервера `hbbs`
- пароли, токены GitHub, сертификаты подписи
- `custom.txt` с чужой подписью

`RS_PUB_KEY` — открытый ключ. Его можно и нужно держать в исходниках и проверять в CI.

## Перед изменением версии или сервера

1. Работайте в ветке `ufc-help`, не вливайте её в `master`: `master` новее базы 1.5.3, merge откатит историю.
2. Проверьте константы в `libs/hbb_common/src/config.rs`:
   - `APP_NAME` = `UFC-Pomoshch` (только латиница, цифры, `-` и `_`)
   - `RENDEZVOUS_SERVERS` = `help.ufcautodiag.com`
   - `DEFAULT_RELAY_SERVER` = `help.ufcautodiag.com`
   - `RS_PUB_KEY` совпадает с `/root/id_ed25519.pub` на сервере, без перевода строки
3. Имя EXE, службы и MSI должно совпадать с `APP_NAME`. Русская подпись «UFC Помощь» остаётся в `FileDescription`.
4. Запустите локальные проверки:

```bash
python3 scripts/check_ufc_help.py
python3 scripts/test_check_ufc_help.py
cargo test --locked -p hbb_common ufc_help_defaults
```

## Сборка в GitHub Actions

1. Push в `ufc-help` запускает **Flutter Tag Build**.
2. Дождитесь зелёного прогона. В логе шаг **Verify embedded server** должен найти `help.ufcautodiag.com` и открытый ключ и не найти публичные `rs-*.rustdesk.com`.
3. Скачайте артефакт `UFC-Pomoshch-<версия>-x64`. Внутри EXE, MSI и `SHA256SUMS.txt`.
4. Push **не** публикует GitHub Release и не перезаписывает уже выложенные файлы.

Закреплённые загрузки CI (SHA-256):

| Файл | Переменная в workflow |
| --- | --- |
| `windows-x64-release.zip` (движок Flutter) | `ENGINE_SHA256` |
| `usbmmidd_v2.zip` | `USBMMIDD_SHA256` |
| `rustdesk_printer_driver_v4-1.4.zip` | `PRINTER_DRIVER_SHA256` |
| `printer_driver_adapter.zip` | `PRINTER_ADAPTER_SHA256` |

Если апстрим заменит файл по той же ссылке, сборка остановится. Тогда скачайте новый файл, пересчитайте SHA-256 и обновите константу в `.github/workflows/flutter-build.yml`.

## Публикация релиза

1. При необходимости поднимите `VERSION` в `.github/workflows/flutter-build.yml` и `upload-tag` в `flutter-tag.yml`. Тег релиза должен быть новым, если старые файлы уже отдавали клиентам.
2. Откройте Actions → **Flutter Tag Build** → **Run workflow** на ветке `ufc-help`.
3. Этот ручной запуск собирает установщики **и** публикует релиз. В релизе должны быть EXE, MSI и `SHA256SUMS.txt`.
4. Убедитесь, что тег указывает на коммит сборки (`target_commitish`), а не на `master`.
5. Сверьте хеши релиза с `SHA256SUMS.txt`.
6. На чистой Windows x64 проверьте:
   - запуск EXE и SmartScreen
   - установку, появление службы `UFC-Pomoshch`
   - пустые поля сервера, статус «готов», ID регистрируется на `help.ufcautodiag.com`
   - входящее подключение по ID и паролю
   - удаление программы

Пока нет сертификата подписи, в инструкции для мастерской оставляйте шаг SmartScreen и проверку SHA-256.

## Если нужен новый сервер или ключ

1. Поднимите `hbbs`/`hbbr`, сохраните закрытый ключ только на сервере.
2. Замените три константы в `config.rs` и те же значения в шаге **Verify embedded server**.
3. Обновите тесты `ufc_help_defaults_are_self_hosted_and_install_safe` и `scripts/check_ufc_help.py`.
4. Соберите клиент заново. Старые установленные копии продолжат ходить на старые встроенные значения, пока их не обновят.

Пустое поле Relay в клиенте **не** означает «взять ретранслятор, который назвал ID-сервер»: сначала подставляется `DEFAULT_RELAY_SERVER`.

## Локальная проверка без Windows-сборки

Этого достаточно для правок документации, констант и workflow:

```bash
python3 scripts/check_ufc_help.py
python3 scripts/test_check_ufc_help.py
```

Полная Windows-сборка локально требует Flutter 3.24.5, Rust 1.75, LLVM, vcpkg и Visual Studio. Для выпуска используйте Actions: там версии закреплены.
