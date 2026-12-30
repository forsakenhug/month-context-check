# Month Context Check

A small Windows-native QA helper for applications that display a month both alone (calendar header) and alongside a day (date widget). Some locales use different grammatical forms in those two contexts. A shared table of month names can silently render incorrect dates.

```powershell
python month_context_check.py ru-RU
python month_context_check.py ru-RU --observed exported.json
python -B -m unittest -v
```

The first command returns the two 12-element calendar month-name arrays from `GetLocaleInfoEx` (with and without `LOCALE_RETURN_GENITIVE_NAMES`). To audit an app, export the **month portion only** of each display context into JSON with keys `standalone` and `date_context`, both containing 12 month strings in calendar order. The comparison ignores capitalization and canonical Unicode composition, but not grammar, punctuation, or other differences. Exit 0: matches the OS; 1: differences; 2: invalid input or unavailable reference. The reference is the local Windows NLS implementation; spelling can vary by OS version and locale overrides. Not a universal grammar standard or a check of arbitrary date format strings, alternate calendars, or abbreviated months. No network or external dependencies.

## Case study

[frame-rust #377](https://github.com/aliumutidiz/frame-rust/issues/377) reports Russian month inflection in date widgets. On main `0ac10edc6873ac75081d753391df24d8c05cacb0`, `crates/widgets/src/win/sources.rs` gets standalone months using `LOCALE_SMONTHNAME1 + i`. `crates/widgets/src/value.rs` uses the same `names.months` for `MMMM` and calendar headers. The built-in folio date widget uses `d MMMM` while the aura date widget uses `MMMM`.

The tests compare a model of the shared table to the actual Windows reference: 12 date-context differences in `ru-RU`, no differences in `en-US`. Russian December alone is `Декабрь`; next to a day it is `декабря`. This is an OS-level/table-level verification, not a compiled or visual test of frame-rust. The built-in widget files and Rust source are not copied here.

API reference: [Microsoft Learn, LOCALE_RETURN flags](https://learn.microsoft.com/en-us/windows/win32/intl/locale-return-constants), [GetLocaleInfoEx](https://learn.microsoft.com/en-us/windows/win32/api/winnls/nf-winnls-getlocaleinfoex).

MIT. Created with AI assistance.
