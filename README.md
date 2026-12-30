# Dragon Quest Builders 2 — Българска локализация 0.1.0-beta.1

## Инсталиране

Изисквания: оригиналната Steam версия за Windows, провереният европейски
DQB2_EU.exe (1.7.3d), и [DQB2 Mod Manager](https://github.com/AcTePuKc/DQB2-Mod-Manager/releases)
с поддръжка на езикови пакети.

1. Инсталирай Mod Manager според неговите инструкции. Не заменяй друг
   dinput8.dll, без да направиш резервно копие.
2. Затвори играта. Разархивирай българския ZIP и стартирай
   **DQB2-Bulgarian-Setup.exe**. Избери папката на играта (Steam >
   Manage > Browse local files) и натисни „Създай българския пакет“.
3. След успешната проверка стартирай играта нормално през Steam.
   Отвори Mod Manager (F1), включи Bulgarian localization от езиковите
   пакети, затвори играта и я стартирай отново.
4. На следващото стартиране играта трябва да е на български.
   Българският превод на самия Mod Manager и други модове е отделен,
   незадължителен пакет с JSON файлове.

Инсталаторът е самостоятелен. Не са нужни инсталирани Python, PowerShell,
допълнителен стартер или промяна на EXE файла на играта. Не се извършва
никаква автоматична активация или мрежово изтегляне. Оригиналните
LINKDATA файлове и записите не се презаписват. Създава се отделен,
проверен кеш от файловете на самия играч. Осигури около 150 MB свободно
място плюс място за разархивиране на инсталатора.

Ако инсталацията откаже заради несъвместима версия или променени оригинални
файлове, не заменяй файла ръчно. Провери версията и целостта на играта
през Steam, след като архивираш конфликтни стари модове. Инсталаторът е
неподписан бета EXE. Провери SHA-256 сумата и източника на изтегляне;
не изключвай защитата на Windows.

## Премахване

Изключи езиковия пакет, затвори играта и премахни само:
`mods/localization-cache/bulgarian-translation-0-1-0-beta-1`.
След рестарт ще се използват оригиналните файлове. Не премахвай
оригиналните LINKDATA архиви или личните си записи. Имена, въведени на
кирилица при локализирана игра, могат да се виждат като други глифове
при връщане към оригиналния език; това е ограничение на шрифта/кодирането.

## Обхват и ограничения

Това е първата публична тестова версия, не окончателен превод.
Обработени са 46 153 текстови полета, включително 19 нарочно запазени
маркера. Направени са 5 777 редакции в 3 551 различни полета.
Кирилската система използва 62 глифа (44 преработени и 18 използвани
повторно); променени са 28 текстурни ресурса и един ресурс за оформлението.
Диалоговият прозорец и динамичните надписи са адаптирани за български.
Инсталаторът възстановява 4 314 променени ресурса и запазва
87 598 непроменени записа на индекса.

Проверени са архивите, шрифтовете, интерфейсът, ранните сюжетни сцени
и избрани механики. Все още се преглеждат диалозите, граматиката около
динамичните имена на предмети, родовите форми, по-късните сцени и някои
непреведени/вградени надписи. Няма обещание за пълна проверка на цялата
игра. Други изпълними файлове, Switch, конзоли и бъдещи версии на играта
не са поддържани от тази бета.

При докладване на грешка: посочи точната реплика, контекста, героя,
мъжкия/женския вариант, и по възможност снимка. Не изпращай лични данни
или записи без нужда.

Благодарности на jerue963410Ai за оригиналния отворен SDK на DQB2 Mod
Manager и за разрешението за общностното му развитие. Оригиналната игра
и нейните ресурси остават собственост на съответните правоносители.
Пакетът не включва оригинални или готови преработени LINKDATA архиви.

---

## English

Windows Steam EU (DQB2_EU.exe, tested 1.7.3d) only. Requires the
[DQB2 Mod Manager](https://github.com/AcTePuKc/DQB2-Mod-Manager/releases)
with independent language package support. Install the manager, close
the game, extract this ZIP and run DQB2-Bulgarian-Setup.exe. Select the
game directory, generate the local cache, start the game, enable Bulgarian
localization in F1, then exit and start again.

This standalone installer does not need an installed Python or change the
game executable, original archives, saves, or startup selection. It
reconstructs the translated cache from your own verified game files and
a resource-difference payload. Around 150 MB of free space is needed
for the cache plus temporary installer extraction. No original or
prebuilt replacement game archive is distributed.

For removal, disable the language package, close the game, and delete
only mods/localization-cache/bulgarian-translation-0-1-0-beta-1.
Never delete the original game archives or saves. Bulgarian player names
may display as substitute glyphs when returning to the original language.

Beta scope: 46,153 localized/processed fields, 5,777 revisions across
3,551 distinct fields, 62 glyph mappings (44 modified), 28 texture
resources and one layout resource. 4,314 modified resources reconstruct
exactly; 87,598 unchanged index records remain unchanged. Menus, early
story and representative mechanics have been tested; later-game QA,
dynamic grammar and some embedded labels remain in progress.
Other executable editions and platforms are not supported.

Thanks to jerue963410Ai for the original MIT-licensed Mod Manager SDK.
Installer runtime license notices are included. The original game and its
assets belong to their respective rights holders.

## Optional Cyrillic keyboard and developer workflow

See [the dedicated keyboard instructions](docs/BULGARIAN-KEYBOARD.md).
The keyboard is optional for name entry; ordinary play uses Steam directly.
For reproducible builds and release automation see [Publishing](docs/PUBLISHING.md).
