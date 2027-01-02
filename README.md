# Dragon Quest Builders 2 — Българска локализация 0.1.0-beta.3

Трета публична бета. Фината редакция и проверката в играта обхванаха Браздополие до края на сюжетната глава и завръщането на Острова на пробуждането. Проверката продължава. Изисква DQB2 Mod Manager 0.1.0-beta.6 (или по-нова съвместима версия).


## Инсталиране

Изисквания: оригиналната Steam версия за Windows, провереният европейски
DQB2_EU.exe (1.7.3d), и [DQB2 Mod Manager](https://github.com/AcTePuKc/DQB2-Mod-Manager/releases/tag/v0.1.0-beta.6)
с поддръжка на езикови пакети schema 3 (beta.6 или по-нова съвместима версия).

1. Инсталирай Mod Manager според неговите инструкции. Не заменяй друг
   dinput8.dll, без да направиш резервно копие.
2. Затвори играта, разархивирай българския ZIP и стартирай
   **DQB2-Bulgarian-Setup.exe**.
3. Избери папката на играта (Steam > Manage > Browse local files)
   и натисни „Създай българския пакет“.
4. Стартирай играта през Steam, отвори Mod Manager (F1), включи
   Bulgarian localization от езиковите пакети и затвори играта напълно.
5. Стартирай играта отново през Steam. Играта вече трябва да е на български.

За въвеждане на имена на кирилица вместо стъпка 5 стартирай
**DQB2-Bulgarian-Keyboard.exe** от [отделния незадължителен пакет (0.1.1)](https://github.com/AcTePuKc/DQB2-Bulgarian-Localization/releases/tag/keyboard-v0.1.1).
Виж [инструкциите за кирилската клавиатура](docs/BULGARIAN-KEYBOARD.md).
Българският превод на самия Mod Manager и други модове е незадължителен.

Инсталаторът е самостоятелен. Не са нужни инсталирани Python, PowerShell,
допълнителен стартер или промяна на EXE файла на играта. Не се извършва
никаква автоматична активация или мрежово изтегляне. Оригиналните
LINKDATA файлове и записите не се презаписват. Създава се отделен,
проверен кеш от файловете на самия играч. Осигури около 200 MB свободно
място плюс място за разархивиране на инсталатора.

Ако инсталацията откаже заради несъвместима версия или променени оригинални
файлове, не заменяй файла ръчно. Провери версията и целостта на играта
през Steam, след като архивираш конфликтни стари модове. Инсталаторът е
неподписан бета EXE. Провери SHA-256 сумата и източника на изтегляне;
не изключвай защитата на Windows.

## Премахване

Изключи езиковия пакет, затвори играта и премахни само:
`mods/localization-cache/bulgarian-translation-0-1-0-beta-3`.
След рестарт ще се използват оригиналните файлове. Не премахвай
оригиналните LINKDATA архиви или личните си записи. Имена, въведени на
кирилица при локализирана игра, могат да се виждат като други глифове
при връщане към оригиналния език; това е ограничение на шрифта/кодирането.

## Обхват и ограничения

Това е третата публична тестова версия, не окончателен превод.
Обработени са 46 155 текстови полета, включително 19 нарочно запазени
маркера. Направени са 6 760 редакции в 4 352 различни полета.
Кирилската система използва 62 глифа (44 преработени и 18 използвани
повторно); променени са 28 текстурни ресурса и един ресурс за оформлението.
Диалоговият прозорец и динамичните надписи са адаптирани за български.
Инсталаторът възстановява 4 315 променени ресурса и запазва
87 597 непроменени записа на индекса.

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

## Бъдещо развитие

В момента работата по локализацията се извършва предимно с помощта на ИИ — от търсенето и редактирането на текстовете до проверките и подготовката на пакетите, с човешка редакция и тестване в играта. Визуален редактор би улеснил преводачите, които предпочитат да работят ръчно. Ако някой желае да разработи такъв инструмент или да допринесе за него, с радост бихме си сътрудничили.

---

[Changelog / Промени](CHANGELOG.md)

## English

**Public beta.3:** Requires DQB2 Mod Manager 0.1.0-beta.6 or a later compatible version with schema 3 language packs. Fine editing and in-game QA have covered Furrowfield through the end of its story chapter and the return to the Isle of Awakening; QA continues. Includes gender-aware room names, the wider dialogue box, the localized map mission marker and the animated Bulgarian battle banner. The optional Cyrillic keyboard 0.1.1 checks font compatibility rather than the translation version. RenderDoc is not required.

Windows Steam EU (DQB2_EU.exe, tested 1.7.3d) only. Requires the
[DQB2 Mod Manager](https://github.com/AcTePuKc/DQB2-Mod-Manager/releases/tag/v0.1.0-beta.6)
with schema 3 language package support (beta.6 or later compatible).

1. Install DQB2 Mod Manager.
2. Close the game, extract the Bulgarian localization ZIP and run
   **DQB2-Bulgarian-Setup.exe**.
3. Select the game directory and create the local language cache.
4. Launch the game through Steam, open Mod Manager (F1), enable
   Bulgarian localization, and completely close the game.
5. Launch the game again through Steam. The game should now be in Bulgarian.

For Cyrillic name entry, run **DQB2-Bulgarian-Keyboard.exe** from the optional
[keyboard package (0.1.1)](https://github.com/AcTePuKc/DQB2-Bulgarian-Localization/releases/tag/keyboard-v0.1.1) instead of step 5. See the
[dedicated keyboard instructions](docs/BULGARIAN-KEYBOARD.md).

This standalone installer does not need an installed Python or change the
game executable, original archives, saves, or startup selection. It
reconstructs the translated cache from your own verified game files and
a resource-difference payload. Around 200 MB of free space is needed
for the cache plus temporary installer extraction. No original or
prebuilt replacement game archive is distributed.

For removal, disable the language package, close the game, and delete
only mods/localization-cache/bulgarian-translation-0-1-0-beta-3.
Never delete the original game archives or saves. Bulgarian player names
may display as substitute glyphs when returning to the original language.

Beta scope: 46,155 localized/processed fields, 6,760 revisions across
4,352 distinct fields, 62 glyph mappings (44 modified), 28 texture
resources and one layout resource. 4,315 modified resources reconstruct
exactly; 87,597 unchanged index records remain unchanged. Menus, early
story and representative mechanics have been tested; later-game QA,
dynamic grammar and some embedded labels remain in progress.
Other executable editions and platforms are not supported.

Thanks to jerue963410Ai for the original MIT-licensed Mod Manager SDK.
Installer runtime license notices are included. The original game and its
assets belong to their respective rights holders.

## Future development

Our current localization workflow is primarily AI-assisted, from searching and editing text to validation and packaging, with human review and in-game testing. A visual editor would make the process more accessible to translators who prefer working manually. Anyone interested in developing or contributing to such a tool is welcome to join us.

## Optional Cyrillic keyboard and developer workflow

See [the dedicated keyboard instructions](docs/BULGARIAN-KEYBOARD.md).
The keyboard is optional for name entry; ordinary play uses Steam directly.
For reproducible builds and release automation see [Publishing](docs/PUBLISHING.md).
