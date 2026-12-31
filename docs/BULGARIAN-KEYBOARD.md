# Незадължителна кирилска клавиатура | 0.1.1

Помощникът е необходим само когато искаш да въведеш име на кирилица.
За обикновена игра с българския превод го пропусни.

1. Инсталирай DQB2 Mod Manager и съвместимата българска локализация.
2. Стартирай играта нормално от Steam, включи българския пакет от F1
   и затвори играта напълно.
3. Разархивирай този пакет и стартирай DQB2-Bulgarian-Keyboard.exe.
   Ако играта е в различна Steam библиотека, избери папката ѝ,
   когато помощникът я поиска.
4. Той стартира играта през Steam. Изчакай съобщението "Bulgarian keyboard
   enabled". Избери кирилската клавиатура в екрана за въвеждане на име.
   Ако вече си в този екран, затвори го и го отвори отново.
5. При следващо въвеждане на име на кирилица стартирай отново помощника.
   За нормална игра стартирай директно през Steam.

Поддържа само проверената Steam Windows EU версия 1.7.3d и съвместим български пакет. Не изисква инсталиран Python. Не променя изпълнимите
файлове, игровите архиви или запазените игри. Временно променя единствено
проверените данни за виртуалната клавиатура в работещата игра; промяната
изчезва при изход. При неподдържана версия или непотвърден кеш отказва.
Експериментален помощник, за който е потвърдено въвеждането в играта.

Клавиатурата вече не зависи от номера на версията на превода. Проверява оригиналния EXE, избрания езиков пакет, целостта на архивите и съвместимия шрифт. При промяна на шрифта може да е нужна нова версия на самата клавиатура.

## English

Optional Cyrillic on-screen keyboard helper for Bulgarian localization
with the verified keyboard font. Ordinary gameplay does not require it. Install the loader
and a compatible Bulgarian localization, launch normally, enable the Bulgarian
package in F1, then completely close the game. Extract and run
DQB2-Bulgarian-Keyboard.exe. It launches the verified Steam EU game and
waits until the Bulgarian archives and keyboard table are ready. Wait
for "Bulgarian keyboard enabled"; reopen the name entry screen if needed.
Repeat only when you want to enter a Cyrillic name in a later game session.

No installed Python is needed. It performs a strictly version-checked
temporary change to the in-memory virtual keyboard data, not executable
code, original archives or save files. No automatic saving. The change
ends with the game process. For diagnostic verification without game
launch or process access, run the EXE with --check (optionally --game PATH).
Unsupported game editions, unknown manifest schemas, altered archive pairs or changed keyboard fonts are refused. Translation-only updates do not require a keyboard update.
Experimental; in-game Cyrillic name editing verified.

Bundled Python, Tcl/Tk, PyInstaller and psutil notices are in licenses/.

## Developer build

Use Windows x64 Python 3.13, PyInstaller 6.20.0 and psutil 7.2.2.
From repository root: py -3.13 -m PyInstaller --onefile --console --noupx --name DQB2-Bulgarian-Keyboard tools/bulgarian_keyboard_launcher.py
The standalone binary passed the exact cache preflight and the user verified Cyrillic editing in a loaded world. This is not an exhaustive controller or naming-length test.
