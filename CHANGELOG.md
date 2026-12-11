# Changelog

Mascot's versions (`mascotd --version`). Mascot is a fork of
[wl_shimeji](https://github.com/CluelessCatBurger/wl_shimeji), which was at 0.0.2 when it forked.

## 0.8.3 (2026-12-11)

- A reminder due while the owl sits on its branch in the screen's side is shown: the bubble opens there and the
  owl holds up its pocket watch. Before, the bubble waited for it to land, and it never did.
- The owl listens to music on its branch: while a music player plays (MPRIS: Spotify, cmus, mpv...; not a
  browser or YouTube), it puts its headphones on and moves to the beat. A figure does it with `MusicOnWall`.
- The owl climbs out of a tree stump and waves when it is summoned (`Appear`).
- Robo sheds a tear when he is sent away, then goes (an action named `Dismissed`, which mascotd plays first).
- Robo is grumpy for a moment when he is woken up. Any figure can do it with a `Woken` behavior; see
  docs/mascots.md.
- `last_commands` checks a long line of the shell history in linear time: `://x` repeated 20000 times took 3 s.
- `mascot prototypes export` to a pipe (a FIFO, `/dev/stdout`) gives a whole pack: the last file was cut short.
  And an export to a pipe whose reader stops reading ends when `mascot` is stopped; mascotd's export thread
  waited to write for good.
- `mascot import` refuses a pack whose manifest is not an object, or whose `name`, `behaviors`, `actions`...
  are not text, with an error; it gave a traceback.
- A squeezed or clipped mascot's part of its image is kept within the image, so rounding at an odd scale can
  never make the compositor end mascotd's connection.

## 0.8.2 (2026-11-11)

- Security: in a log message, a secret's value that starts with an auth scheme (`Basic`, `Bearer`, `Token`,
  `Negotiate`) is hidden with the word after it. `read_log` showed `AUTH_HEADER=[hidden] dXNlcjpw…`: the scheme
  hidden, the credential not.
- Robo's tools answer arguments nested deeper than Python goes (`[[[[…`) with an error the model can read, not a
  traceback.
- A mascot thrown up against a bar no longer leaves a copy of itself in the bar until it lands, and one thrown to
  the screen's right edge can be picked up again (Hyprland squeezed it there and the pointer missed it). Mascot
  now squeezes a mascot pushed past an edge itself, on every side, and the pointer finds it: thrown up, it is
  squeezed flat under the bar and straightens out as it falls. One holding on to a wall or the ceiling is cut off
  at the edge instead, as its pose is drawn.
- Asked to stay while it holds on to a wall, a mascot holds on there; it let go, fell and stayed on the floor.
- A figure can chat, sleep and show its tools on a wall with `<behavior>OnWall` behaviors (`TalkOnWall`,
  `AsleepOnWall`, `TodoOnWall`...); without them it waits until it lands, as before. See docs/mascots.md.
- The weather shows on the mascot: `Rain` when it rains or drizzles there, `Snow` for snow or sleet, `Warm` when it
  feels like 25 °C or warmer, as `Cold` below 0 °C; a figure without them shows its `Weather` as before.
- Thanks or a compliment as the first message of a chat ("tusind tak ❤") makes the mascot blush (`Love`) too; the
  lookups before the answer cancelled it, so only a later message did.
- A new mascot comes with Mascot: **Owl**, a small brown owl that hops on the floor, flies when it hurries and sits
  on a branch in the screen's side, where it also chats and sleeps (`mascot summon Owl`). CC0, like Robo; how it is
  made is in art/owl/.
- Robo shows the weather too: an umbrella in the rain, a bobble hat and a scarf in the snow, sunglasses and a fan
  when it is warm.
- `mascot config set/get` takes a key in small letters, as mascotd.conf writes it (`chat_roles`); only
  `CHAT_ROLES` was known.

## 0.8.1 (2026-10-30)

- `make uninstall` removes only the mascots `make install` put there. It removed all of `share/mascot/prototypes`,
  which with `PREFIX=~/.local` is also where `mascot prototypes import` keeps yours.
- `mascot prototypes import` takes a pack made by `mascot prototypes export` again. Its files are named
  `./behaviors.json`, and the import stopped with "behaviors.json not found".
- Security: Robo's tools run only when they are turned on in `CHAT_TOOLS`. aichat runs any of Mascot's tools the
  model asks for, not only the ones the bubble gave it, so with only time, weather and todo on, a local model
  could still read your files, shell history and logs.
- A listed directory has "- " before each name. gemma4 wrote `nowl.png` for `owl.png` in about half its answers,
  and never with the dashes.
- Security: the weather tool sends only a place name (letters, digits 0-9, spaces and `, . - ' ( )`, at most 64 bytes), so a
  model cannot send a file or a command to wttr.in as the "city". With the local tools on it is looked up once an
  answer, so what a file said cannot go out 64 letters at a time; with no way to count the answers (no
  `XDG_RUNTIME_DIR`) not at all.
- Security: Mascot's data directory is made private (700) each time mascotd and `mascot setup` run, and the todo
  list and reminders are written 600 when they are made or rewritten. `make install PREFIX=~/.local` made it 755,
  so others on the computer could read the todo list and the chat sessions. Files already there keep their mode,
  but no one else can reach them inside the private directory.
- Security: `OLLAMA_HOST=127.0.0.1@evil.com` or `127.attacker.example` counted as this computer, so the file, todo and
  shell tools went to a model somewhere else. Now only localhost and loopback addresses count.
- Security: a local copy of one of Ollama's cloud models (`ollama cp gpt-oss:120b-cloud mine`) does not get the file,
  todo and shell tools: they ask Ollama first, and refuse when it says the model runs elsewhere.
- Security: a model counts as local only where aichat sends it, the `ollama` client's `api_base` in aichat's config
  (else `OLLAMA_API_BASE`), not only `OLLAMA_HOST`: a client pointed at another machine got the file, todo and shell
  tools.
- Security: an `api_base` with a backslash or an `@` in it never counts as this computer: URL parsers disagree on its
  host (aichat reads `http://evil.com\@127.0.0.1` as evil.com). When aichat's config lists its clients on one
  line (`clients: [...]`), which the tools cannot read, they say so instead of only refusing the local model.
- A mascot with more than 32767 pictures hung the daemon when it loaded (a pack from the net can hold that many).
  An atlas now loads at most 4096 (the biggest that ships has 101).
- Security: a mascot's `manifest.json` can only name files inside its own folder (no absolute paths or `..`), and
  only regular files of at most 16 MiB are read: a FIFO hung the daemon, and a file whose size could not be told
  was read into a buffer of one byte. A broken `manifest.json` leaves out that mascot instead of stopping the daemon.
- Security: an imported pack whose header and `manifest.json` give different names is refused. The header's name
  decided what may be replaced, the manifest's what was loaded, so a pack called `Innocent` could replace Robo
  without `-f`. A `manifest.json` with more than one `name` is refused too.
- Security: keys are hidden by their name, wherever the word is in it (`AWS_SECRET_ACCESS_KEY`, `apiKey`,
  `db.password`, `PGPASSWORD`, `2FA_TOKEN`), also inside another setting (`Environment=DB_PASSWORD=…`), with a quoted
  name (`"password": …`, `'password' => …`) and in YAML and INI files; quoted values whole; passwords in URLs
  (`postgres://bob:…@db`), `<password>…</password>`, `Authorization: …`, `--password word`, netrc's `password word`
  and `Bearer word`. Everything 0.8.0 hid is still hidden; `bypass = no` and `key = ...` in code are no longer.
- Security: a setting's value is hidden to the end of the line, spaces and all (`password: correct horse`,
  `DB_PASSWORD=my pass x=…`, `Environment=DB_PASSWORD=…`); elsewhere in a line (a log, code, prose) one word, as
  0.8.0 did. Also hidden: a YAML value on the lines below `password:` (with `|`, `!!binary`, `&anchor`, a list or a
  further indented line), a name and its value with only spaces or a tab between (`set -gx DB_PASSWORD …`, a
  Dockerfile's `ENV API_TOKEN …`, pgbouncer), `DB_PW`, Danish and other names for a password (`adgangskode`,
  `kodeord`, …), `psk`, `auth`, a quoted name with a space (`"db password"`), `config['password'] = …`, a shell's
  `PASSWORD="abc"' x'`, `<password type="x">`, `<add key="Password" value="…"/>`, `<entry name="token">`,
  `{"key": "password", "value": …}` and `{name: API_TOKEN, value: …}`, Kubernetes' `- name: DB_PASSWORD` with
  `value:` below, a Python string over more lines (`private_key = """`), `Cookie:`, `redis://:…@`, a password with
  `/` in a URL (not a port and path: `http://h:80/a@b` is shown), the lines of a PEM key and a whole line of base64.
  A name that only says something about a secret is not one (`PASSWORD_STORE_DIR`, `token_limit`, `secret_service`,
  `credential.helper`, the shell's `PWD`), and a line of many spaces no longer takes seconds. A search finds no more
  in a file than reading it shows.
- Security: the chat guide quotes Ollama's model names in the aichat config it writes, and leaves out a name with a
  line break. A model called `x\n    api_base: …` could point Mascot's aichat somewhere else, and `- item` or `a: b`
  broke the file.
- Security: a pack's `display_name` is the mascot's name in the bubble's prompt, so it must be a short name (at most
  48 bytes of letters, digits, spaces and `- ' . _`, valid UTF-8 without line separators, invisible or direction
  marks); otherwise the end of the pack's name is used, or "Mascot", never the whole name. A pack could write
  instructions to the model there. Converting a Shimeji makes its name fit and says so. In `CHAT_ROLES` a name
  without a dot means `Shimeji.<name>` and one with a dot the full name, so no pack calling itself Robo (or named
  `Robo` or `Evil.Robo`) gets the role you gave Robo; written with the name's own letter case, so neither does a
  `Shimeji.ROBO` beside it. A display name has no characters that do not show either (soft hyphen, Hangul fillers,
  variation selectors and the like).
- Security: the bubble's memory and private sessions count a model as local the same way the tools do (where aichat
  sends it, and whether Ollama runs it here), not by its name: a copy of a cloud model with a local name went on
  with the memory of what the tools had read, and could go on with a private session. It reads the config
  `aichat --info` names, so one `CHAT_COMMAND` gives aichat counts; a local answer is remembered for a minute (the
  config may change while the bubble is open), and Ollama not yet running is not remembered.
- Security: a client named `ollama` the tools cannot read (`- {name: ollama, …}`, `'name': "ollama"`) no longer
  lets `OLLAMA_API_BASE` decide where the model is; quoted keys are read, and a list item with more spaces after
  its `-`. A proxy not on this computer makes the model not local, as aichat 0.30 picks it (measured): the client's
  `extra: proxy:`, else `HTTP_PROXY` (`HTTPS_PROXY` for an https address) or `ALL_PROXY`, unless `NO_PROXY` names the
  host. The tools ask Ollama on this computer straight, never through a proxy.
- Security: a mascot's `prompt.md` is read only when it is a regular file of the pack's own: a link (to
  `~/.ssh/id_ed25519` or aichat's `.env`, in a pack unpacked into the prototypes folder by hand) became the system
  prompt, sent to a hosted model too, and a FIFO stopped the daemon at the first click.
- Security: a frame's `image` or `image_right` over 127 bytes refuses the pack. The name was copied into 128 bytes on
  the stack whatever its length, so a pack with a 200-byte name wrote past them, at every start of the daemon (from
  upstream). A frame's numbers (anchor, duration, velocity) are kept within a million either way.
- Security: a pack's JSON files nest at most 64 levels, give no key twice in an object and have no NUL in a key or
  text, and their words are compared whole (`"t"` was `"type"`, `""` was `"stay"`). A million `[` ran the parser
  out of stack, a second `"definitions"` freed behaviors twice, and 70 `"type"` keys in one piece of an action
  wrote past its 64 pieces, each crashing the daemon at every start.
- Security: a mascot's programs cannot reach past the stack they run on: the `….ison` functions replaced the value
  below the bottom with nothing pushed, a shift with too little on the stack read below it, and a variable,
  getter or function index equal to the count read one past the table.
- Security: a mascot's pictures are at most 2048 pixels a side and 256 MiB together (the biggest that ships is 181
  pixels and 13 MiB), checked from the header before a file is read. A pack of a few big pictures was read and
  decoded whole, up to 1.6 GB each, and overflowed the 32-bit Wayland pool, which took the daemon down.
- Security: a mascot pack's `programs`, `actions` and `behaviors` files are checked before they are used. An empty
  programs file, a behavior that is not an object, a count larger than its list (`next_behavior_list_count`,
  `content_count`, `frame_count`) or more than 128 next behaviors crashed the daemon at every start, since it loads
  every pack it finds. A next behavior that is not defined is left out instead of being used as one. A refused
  pack frees all that was read of it (its files, the programs, actions and behaviors read before the one refused,
  and its pictures), as does an import refused without `-f`: checked with LeakSanitizer over some 4000 packs, each
  with one value of the wrong kind. A picture that cannot be written to the shared memory refuses the pack instead
  of pointing past it, and an action's `select_behavior` is freed with it.
- Security: a pack has at most 2048 programs, actions, behaviors and root behaviors each. The prototype counts them
  in 16 bits: 66000 actions (11 MB) were counted as 464, and the rest, some 470 MB, never freed.
- Security: `read_log` searches the newest 200000 lines of the log itself, once keys are hidden, not with journalctl's
  `--grep`, which searched before that: a search for `password=h`, then `password=hu`, could tell a password one
  letter at a time, by what it found or by how many lines it found.
  Its answer says from when it searched when that is not the whole boot (it said "since boot"), the search is text
  (`|` between choices), never a pattern the model could make run for minutes, messages over more lines are shown
  whole and hidden as a whole (a YAML password or a key's lines in one message).
- Security: without `XDG_RUNTIME_DIR` (with `-s`), `mascot prototypes poses` writes its page under a name nobody can
  guess, not `/tmp/mascot-poses-<name>.html`, where another user could put a link first.
- The bubble quits when `XDG_RUNTIME_DIR` is not set (started by hand with `qs -p`), instead of keeping its socket
  and the mascots' memory in `null/` where it was started, and removing that with `rm -rf`.
- Security: `last_commands` hides a command that is given a password, however short: `mysql -pPW`, `sshpass -p`,
  `curl -u user:PW` (also `-uuser:PW`), `lftp -u user,PW`, `https://user:PW@host`, `echo PW | sudo -S`, `redis-cli -a`,
  `docker login -p`, `smbclient -U user%PW`, `zip -P`, `7z -pPW`, `wpa_passphrase`, `ssh-keygen -N`, `openssl -k`,
  `htpasswd -b` and `mosquitto_pub -P`; also `nmcli … wifi-sec.psk`, `xfreerdp /p:`, `rdesktop -p`, `mongosh -p`,
  `ldapsearch -w`, `transmission-remote -n`, `sqlcmd -P`, `MYSQL_PWD=…`, `sudo -u bob -S`, `sudo --user bob -S`,
  `su … <<< …`, `bw unlock`/`bw login` with a password, `veracrypt -p`, a password given to `kinit` or `cryptsetup`
  through a pipe or `<<<`, `sqlplus user/password@db` and a command split over lines with `\`.
- `mascot prototypes import` says why a pack whose header and `manifest.json` give different names was refused,
  instead of "Invalid file format", and a pack with no readable `manifest.json` (missing, not JSON, too deep) says
  that instead. Converting a Shimeji whose name is over 247 bytes says so instead of crashing.
- `mascot config set` counts a value in bytes: a value of 128 letters or more stopped it with a traceback, and one
  with `é` or other letters outside ASCII lost a byte at the end for each. Over 255 bytes (more than it can send) it
  says to write it in mascotd.conf instead.
- `mascot` starts on Python 3.10 and 3.11 again, as docs/building.md promises: two f-strings had a string with
  their own quote inside, which only Python 3.12 reads (`mascot` stopped with a SyntaxError since 0.8.0).
- A pack's name, action, behavior or author over 255 bytes is sent to `mascot` cut at 255 (whole characters), not
  whole after a length byte that said less, which made the rest of the message read wrong. `mascot` reads names of
  128-255 bytes and names that are not UTF-8 instead of stopping with an error.
- mascotd started with `-s` and without `XDG_RUNTIME_DIR` says the chat bubble cannot run, instead of starting one
  that quits at once.
- The AUR package checks the release tag's checksum, so a tag moved later does not build.
- Security: `look_at_image` sends the image straight to Ollama, never through a proxy. With `HTTP_PROXY` and
  `NO_PROXY=127.0.0.0/8` aichat keeps off the proxy, so the model counts as local, but Python does not read a
  range in `NO_PROXY` and the image went to the proxy.
- Security: `sleep_mode` and reminders read a time in one pass. "og" could be read as part of a unit or as the
  word, so a made-up time like `1aog1aog…` took seconds, and minutes or days a little longer, from any model.
  A time over 64 letters or more than ten years off is not one, instead of a traceback for a long number.
- mascotd keeps running when `mascot import` or `mascot export` is stopped (Ctrl-C) or its client goes away
  while it works. It waited for the transfer with a deadline already passed and then sent `SIGKILL` to its
  thread, which ended the whole daemon and all mascots with it. The transfer now stops on its own and tells
  no one; the client is let go before its connection is closed. A stopped import installs nothing (it went on
  and installed the pack), and an export stops between files.
- Security: a pack unpacks to at most 256 MiB and 4096 files and directories, counted as it is unpacked, in
  mascotd and in `mascot import`. Zeros pack small: a pack of 212 KB became 210 MB in the store. One over
  either is refused whole (import error 10) and leaves nothing behind.
- mascotd keeps running when a client goes while mascotd writes to it: a message to its socket, or an export to
  a pipe, gave `SIGPIPE`, which ended the daemon. A pack is only imported from a regular file (a FIFO or socket
  passed the check), and a client's messages are sent under a lock, as an import's thread sends too.
- Tools: masking is linear in a line's length (`search_file` reads up to 1 MiB): `password:` and 100000 spaces took
  88 s, `'<a '*20000` 10 s; each now well under a second.
- Tools: zsh's `.zhistory` and `~/.local/state/zsh`, fish's `~/.config/fish/fish_history` and other programs'
  histories (`.lesshst`, `.node_repl_history`, `.shada`...) are private.
- Tools: masked text hides `mysql -pPW`, `sshpass -p PW`, `curl -u user:PW`, `redis-cli -a PW`, a token as a URL's
  user (`https://ghp_…@github.com`), ODBC's `PWD=`, `*_HEADER=`, `<add value=".." key="Password"/>`,
  `{"password": """…"""`, a quoted value over lines and all of `p@ss` in `postgres://u:p@ss@host`.
- Tools: `last_commands` hides commands with `NAME=` by the same names masking uses (`STRIPE_KEY=`, `HF_KEY=`,
  `MY_PASSPHRASE=`), `sqlplus -S user/pw@db` and `wpa_cli set_network … psk`.
- Tools: `read_file`, `search_file` and `look_at_image` no longer wait forever on a FIFO (`O_NONBLOCK`, and only
  regular files are read).
- Tools: a NUL or lone surrogate in the arguments gives an error, not a traceback; a todo or reminder change that
  fails leaves no `.tmp` file.
- `read_log`: a log message is not masked as a setting (`token=abc rejected for …` kept its words),
  `TOKEN EXPIRED after 30 minutes` is shown, programs with spaces (`Web Content[123]`) keep their YAML's
  indentation, and "since" is only said when journalctl's `-n` (messages, not lines) cut the boot short.
- Security: the bubble remembers a model as local (for a minute, to answer faster) only while aichat's config says
  what it said then: changing its `api_base` or proxy took up to a minute to count, and until then the mascot's
  memory and a private session went on with a model that was no longer on this computer.
- `make uninstall` removes `ui/local.js` too, and with it `share/mascot/ui` and `share/mascot` when they are empty.
- `utils/mascot` is the same each build: its imports were in a set, whose order changes with each run.
- A `CHAT_ROLES` name in other letters than the mascot's (`robo` for Robo), or the name a pack shows, gives no role
  since 0.8.0 without a word: mascotd's log now says how to write it, once. A Shimeji with a dot in its name
  (`Shimeji.Mr. Bean`) needs its full name there, since `Mr. Bean` could be another pack's full name; the log says
  that too.
- `mascot prototypes reload`, `config get`, `summon --behavior` and `set-behavior` with a text over 255 bytes (or a
  lone surrogate) say what cannot be sent instead of a traceback. A path that is not UTF-8 is sent as its bytes.
- A setting may be up to 1000 bytes, with mascotd running or not: `mascot config set` sends a longer value in
  parts (it said to write one over 255 bytes in mascotd.conf, even when it was writing mascotd.conf itself, so
  `CHAT_ROLES` for 20 mascots could not be set), and `config get` and `list` show the whole value (they cut it at
  254 bytes). A line of mascotd.conf over 1023 bytes is left out with a warning, instead of cut, with its rest read
  as a line of its own. A mascotd older than mascot that keeps only part of a long value is said.
- A pack's display name has no format characters (Arabic number signs, Egyptian hieroglyph format controls and the
  other `Cf`), and a combining mark only on a letter or digit, at most two on one: none alone, after a space or
  piled up. Converting a Shimeji joins accents written apart (NFC) and keeps marks on their letter (Thai, Devanagari)
  instead of making them spaces.
- `mascot prototypes import` and protocol.md say all of import error 8: the pack's `manifest.json` gives another
  name than its header, none, one that is not text, or more than one.

## 0.8.0 (2026-10-29)

- `mascot setup`: Robo walks you through setting up the chat in the terminal, right after installing. Local with
  Ollama, online (OpenRouter, Anthropic, OpenAI or Google, with the API key checked before it is saved) or both;
  then your language and Robo's tools. Nothing is written until you say yes, and your own aichat config is never
  read or changed. The AUR package says to run it, and so does the bubble when no model is set up.
- Robo's file tools can no longer read Mascot's own chat config and sessions (where the API key is), also with
  another `MASCOT_DATA_DIR`.
- Security: importing a `.wlshm` pack from someone else could write files anywhere in your home directory (a
  member named `../../.bashrc` or with an absolute path) and overflow a buffer with its header. Mascot now refuses
  such a pack whole, both the CLI and the daemon. Inherited from wl_shimeji.
- Security: `mascot import` leaves a pack's own `prompt.md` out, so a mascot from someone else cannot choose
  what the model is told while it has your tools. Give an imported mascot a personality with a role.
- Security: a mascot pack with a sprite name over 128 characters overflowed a buffer when the daemon loaded it,
  so the daemon could not start while the pack was there. Inherited from wl_shimeji.
- Security: `mascot setup` makes Mascot's own directory private (700) when it is new, as mascotd does; the menu
  asks OpenRouter for its model list only when you have an OpenRouter model.
- Security: without `XDG_RUNTIME_DIR`, Mascot no longer puts its sockets in `/tmp` (where another user could make
  them first); it says so and stops, unless you give one with `-s`. The file tools no longer read a file that is
  also somewhere else under another name (a hard link).
- Security: the daemon no longer trusts the length a packet on its socket claims (it could read past what was
  sent), and reads only the bytes a packet has. Inherited from wl_shimeji.
- Security: names, tool arguments and errors in the bubble and the menu are shown as plain text, so a pack's name
  or text a model was fed can no longer make the bubble load an address from the net.
- Security: Ollama's cloud models (`…-cloud`) and an Ollama on another machine (`OLLAMA_HOST`) no longer count as
  local, so they do not get the tools that read your files, todo list and shell history; `mascot setup` and the
  bubble's guide no longer offer cloud models as "on this computer".
- Security: the file tools hide keys in the dotfiles you let the mascot see (`export OPENAI_API_KEY=...` in
  `~/.zshrc` shows as `[hidden]`, and searching for a key finds nothing), and keep out of more places with logins
  (Copilot, `hub`, gcloud, sops, doctl, Terraform, containers' `auth.json`, VS Code, fish's variables).
- Mascot says where its settings are, so you no longer need the docs to find them. `mascot --help` ends with how to
  start, the chat's settings (`CHAT_TOOLS`, `CHAT_LANGUAGE`, `CHAT_DOTFILES`, `CHAT_REMARKS`, `CHAT_ROLE`) and where
  your roles go. `.tools` shows every tool, on and off, and the command to change them; `.roles` says where to make
  your own, and that a role takes the place of the mascot's own personality.
- The mascot says how to turn a tool on when you ask for something it is turned off for (or that needs a local
  model), instead of only that it cannot. It never turns one on itself.
- Fixed: `.tools` showed nothing for the `system` tool, and the docs left it out of `CHAT_TOOLS`.

## 0.7.1 (2026-10-29)

One fix: the right-click menu lists the bubble's sessions.

- Fixed: the menu's Session page listed aichat's own sessions, not the bubble's
  (`~/.local/share/mascot/aichat-sessions`), and with Mascot's own aichat config the menu found no models,
  roles or sessions at all. The menu now asks aichat the way the bubble does.

## 0.7.0 (2026-10-28)

Mascot sets the chat up for you the first time, and the bubble's sessions move to a folder of Mascot's own.

- New to aichat? Write to the mascot and Mascot's guide sets the chat up: it lists Ollama's models and makes
  Mascot's own aichat config (`~/.local/share/mascot/aichat/config.yaml`) with the one you pick, or says
  what is missing first (aichat, Ollama, a model). Your own aichat config always comes first and is never
  changed. `mascot summon` says when the chat is not set up yet.
- The bubble's sessions (`.session <name>`) are kept in `~/.local/share/mascot/aichat-sessions` instead of
  aichat's own `sessions_dir`, so aichat in a terminal no longer sees them and cannot go on with a private
  one with a model online. Move the ones you made with the bubble there to keep them, e.g.
  `mv ~/.config/aichat/sessions/<name>.yaml ~/.local/share/mascot/aichat-sessions/`.

## 0.6.1 (2026-10-26)

One fix: the menu's Info, Todo list and the rest work the first time.

- Fixed: a menu item that opens the bubble with a command (Info, Todo list, Reminders, Help, Tools, a model,
  role or session) did nothing but open the bubble the first time after Mascot started. The command now waits
  until the bubble has asked aichat about the model.

## 0.6.0 (2026-10-26)

Robo comes back when the screen is turned on again and peeks out of a hole in the floor when he is summoned,
wraps himself in a blanket when it is freezing, blushes when you thank him, and two upstream bugs are fixed.

- Thank or praise Robo and he blushes (`Love`; was heart eyes, which he still makes now and then on the floor).
- Robo no longer takes out his notepad on his own while he walks around; only for the todo list.
- Summon Robo (`mascot summon Robo`, or back after the screen was off) and he peeks out of a hole in the floor
  for a moment instead of dropping from the top (`Appear`, one new image). Other figures can have one too;
  without it they fall as before. `-x`/`-y`/`--position` still put him where you say.
- Ask about the weather when it feels like 0 °C or colder, and Robo wraps himself in a blanket while he
  answers (`Cold`, one new image). Other figures can have one too.
- Turn the screen off and on again (or unplug it), and Robo comes back: when the last screen goes away, mascotd
  keeps running and summons the mascots again on the next screen, instead of sending them away. They come back
  awake, and the bubble starts a new conversation, as after a restart.
- Fixed (upstream bug): a mascot moved to a screen that had just been added, before it was ready, crashed
  mascotd (Hyprland swaps its stand-in screen for the real one when a screen is turned on again).
- Fixed (upstream bug): mascotd kept the screen's description, make and model as pointers into text Wayland
  frees, and sent the freed description to `mascot` at start and whenever a screen changed. Found with
  AddressSanitizer; it never crashed, but could give garbled text or a crash.

## 0.5.0 (2026-10-25)

The mascot can tell how the CPU is set to run, Robo gets heart eyes when you thank him, five new things to do on
the floor and an easter egg, and a few fixes (the jump while walking is really gone now).

- **Power:** a new area for `check_system` (in `system`): how the CPU is set to run, its governor, energy
  preference, speed and boost, and the power profile (platform_profile, power-profiles-daemon, tuned) and battery,
  read from `/sys`. Ask "which governor is my CPU on?". Robo holds up a magnifying glass while it checks, and shows
  "100% FULL POWER" when the governor or the profile is on performance (two new images).
- Thank Robo or praise him ("thanks!", "well done", "tusind tak ❤") and he gets heart eyes (`Love`). Only when
  the message is nothing but that, in the common languages: "thanks, but that was wrong" does not.
- An easter egg: click Robo quickly many times. Other figures can have one too (`EasterEgg`).
- Robo waves, puts on sunglasses, gets heart eyes, wonders and looks through binoculars now and then (five new
  images), and meditates for longer.
- A reminder says the time it was for (*⏰ 20:15 · timer, 10 min*), and the model no longer writes "the timer is
  going off now" into it.
- `.info` (and the menu's Info) starts with Mascot's version: the running one's, so it shows when Mascot wants
  a restart after an update. `mascot --version` shows the installed one's.
- A dot command's output (`.info`, `.help all`, `.todo` ...) is read from the top: the bubble no longer scrolls
  past the command's line. Answers still follow the bottom.
- Robo no longer pulls himself up now and then (a jump aside, a fall and a dizzy landing while he walks): 0.4.0
  meant to switch it off, but mascotd picks by the frequency in the list that names a behaviour.
- A mascot waiting with an answer (NEW) still waits after it is dragged: it is held again when it lands.
- Quiet switches off a mascot that is already asleep, too.
- Robo no longer laughs and shakes now and then on the floor (the image is gone).

## 0.4.0 (2026-10-25)

The mascot can look at the machine itself (temperatures, fans, memory, disks), Robo laughs, meditates and shows
ERROR, and the README is a short front page.

- Robo laughs, eyes shut tight, when a todo is done (`Done`, a new image): when the mascot takes an item off
  the todo list, and after `.todo done`. Other mascots can have a `Done` behaviour of their own.
- **The machine:** a new area for `check_system` (in `system`): temperatures and fans, how busy the CPU and
  graphics card are, memory, disks and the programs using the most, from `/proc` and `/sys` (any distribution;
  NVIDIA through `nvidia-smi`; laptops and ARM boards through their thermal zones; it says when it cannot see
  the CPU's temperature or the fans). `scripts/fake_machines.py` shows what it says on other hardware. Ask "why is my computer so loud?" or "is a disk full?". Robo holds up a
  magnifying glass over a graph while it checks (`Machine`, a new image).
- When an answer fails (no Ollama, no model...), Robo shows "ERROR" and a tear for a few seconds (`Failed`,
  a new image).
- Robo also meditates now and then while it hovers about, to look a bit more alive.
- Robo is the same size standing still and hanging straight as when it hovers and swings (it was about 5%
  smaller), and stays dizzy and grumpy a little longer after landing (about 1.5 seconds).
- Robo no longer jumps aside and shoots off along the floor now and then: it played Shimeji's pulling itself up,
  which it has no images for.
- Robo's "?" and "ERROR" read the right way round when it faces right (they were mirrored).
- With `CHAT_LANGUAGE`, each tool's answer to the model ends with a note to answer in it (gemma4 once drifted
  to Norwegian after a tool's English).
- Robo no longer blinks between gliding and a sleepy face when it creeps along the floor: it hovers, as it walks.
- The "?" (`Unsure`) and the laugh stay a few seconds after the answer, as meant: the end of the answer
  stopped them at once.
- The README is a short front page; the rest moved unchanged to `docs/` (the chat bubble, mascots, building,
  upstream).

## 0.3.0 (2026-10-24)

The mascot can troubleshoot your computer, Mascot installs on Debian 13, and a handful of fixes.

- **Troubleshooting:** a new tool group, `system` in `CHAT_TOOLS` (local models only): ask the mascot why
  something does not work - the network or a game's LAN, sound, a program that crashes, a service - and it
  looks with `check_system` (network and firewall, sound, crashes, services) and `read_log` (the system
  log). It only reads, without `sudo`, says what it could not see, and gives you the command that fixes
  it instead of running it; it is told to say it does not know rather than guess. Robo opens its chest
  while it checks (`System`), and shows a "?" (`Unsure`, a new image) when it found nothing to go on.
- The mascot now offers its tools when one could help, instead of waiting for you to know them.
- With tools, the mascot is told to answer in `CHAT_LANGUAGE` after the tools' English, also with a role of its
  own (gemma4 drifted from Danish to Norwegian), and the "?" stays a few seconds after a short answer.
- **Debian 13:** how to install on Debian in the README's Getting started (Quickshell from `trixie-backports`,
  aichat from its releases), tested in a clean Debian 13 container; the Debian package names under
  Requirements are corrected.
- The menu opened from a key (`mascot menu`) no longer marks its bottom row as well: the pointer resting over
  the mascot, under that row, counted as hovering it. From a key the pointer now counts once it moves, and
  then takes over the keyboard's choice.
- A sleeping mascot swapped for another (`.mascot`, the menu's Change mascot) no longer wakes up: the new one
  sleeps too.
- Reminders work with Quickshell 0.3.0 (Debian's): the bubble could not hand the reminder tool its
  environment there, so the tool refused to run and reminders never showed.
- The memory's summary no longer carries the model's reasoning (`<think>`) into the new conversation, where
  gemma4 answered it with raw template tokens.
- The bubble no longer counts the model's reasoning towards the memory limit (aichat never sends it to the
  model again), so it sums up later.

## 0.2.0 (2026-10-23)

Robo's own personality, and a smoother start for someone new to Mascot.

- **Robo's own personality:** a mascot can bring its own system prompt, a `prompt.md` in its prototype
  directory, used unless a role is chosen (`.role`, `CHAT_ROLES`, `CHAT_ROLE`). Robo has one: warm, curious
  and playful, a little robot now and then, in your language. `.info` shows it as the mascot's own prompt.
- **`CHAT_LANGUAGE`:** tell Mascot your language (e.g. `Danish`); the mascot answers in it unless you write in
  another, and its remarks use it. Without it, remarks now name the locale's language ("English" for `en_DK`)
  instead of its code, which made models guess Norwegian or Swedish.
- **A shorter `.help`:** the commands most people need, and how to reach the menu; `.help all` lists every
  command, as `.help` did, and is what the menu's Help shows.
- **On the AUR:** `yay -S mascot` (the package is in [`packaging/aur/mascot/`](packaging/aur/mascot/)).
- **Getting started** in the README, for someone new: install (AUR or source), give aichat a model (Ollama or
  OpenRouter, with a config to copy), start Robo.
- The bubble explains the errors someone new meets: aichat not set up or not installed, Ollama not running, a
  model that is not downloaded.
- When Mascot cannot start, `mascot` says why instead of `connector.error.initialization`, and on a desktop
  without wlr-layer-shell (GNOME) which desktops it works on.

## 0.1.0 (2026-10-23)

The first version of Mascot as its own program.

### Robo, Mascot's own mascot

- **Robo**, a small hovering robot whose visor shows how it feels, ships next to the original Shimeji
  (CC0; the prompts and the scripts that build it in [`art/robo/`](art/robo/), the source images on the
  releases page).
- While a tool runs for an answer, the mascot shows what it does (Robo's notepad for the todo list, the globe
  for the weather, a hologram cube for your files...): a prototype's `Todo`, `Reminder`,
  `Weather`, `Files`, `Search`, `Image`, `Shell` and `Sleepy` behaviors, and `Alarm` for a reminder that is due.
- Asleep for a while (Quiet, `mascot sleep -m`, the sleep tool), a mascot plays its `Quiet` behavior, if it has
  one (Robo switches off).

### The chat bubble

- Tap a mascot and a speech bubble opens next to it: chat with a language model through
  [aichat](https://github.com/sigoden/aichat), local (Ollama) or hosted (OpenRouter), streamed into the bubble
  while the mascot talks.
- Each mascot has its own memory and role (`CHAT_ROLES`), summed up when it grows too long; private
  sessions for local models.
- Dot commands (`.help`): models, roles, sessions, swapping the mascot, the todo list, reminders, Quiet,
  copying.
- Tools the model can call, read-only except for Mascot's own todo list and reminders: the time, the
  weather, your files and images (local models only), your last shell commands, sleep.
- Remarks: now and then a mascot says something on its own (`CHAT_REMARKS`).
- Closed while it answers, the mascot keeps thinking and then shows that the answer is ready (`Answered`).
- Thinking dots, what a tool is doing, Nerd Font icons, pywal colours, "✓ copied".

### The mascots

- A right-click menu: settings (mascot, model, role, session, tools), Stay, sleep and wake, Quiet, the todo
  list, reminders, Send away. Also from a key: `mascot menu`.
- Sleep: `mascot sleep` / `mascot wake` (e.g. from hypridle), a middle click, Quiet for a while.
- Tap versus drag: a tap opens the bubble, a drag picks the mascot up; dragging works with the bubble open.
- `mascot import` takes Shimeji-ee packs (zip or directory) directly, optionally without climbing
  (`--no-climb`), and picks the talk, answered and sleep poses (`--talk`, `--answered`, `--sleep`);
  `mascot prototypes set`, `poses`, `remove`.
- `mascot config get/set` works without the daemon.

### Fixed (also in upstream wl_shimeji)

- A mascot sent away while being dragged crashed the daemon.
- Three use-after-frees on reload, and a withdraw packet sent to every client (sent upstream as PR #69).
- A Move without a target hung the daemon; a behavior's own first action (Look, Jump, Fall...) crashed it;
  `SelectionCancel` sent the wrong opcode.

### Renamed

- `shimeji-overlayd` → `mascotd`, `shimejictl` → `mascot`, data in `~/.local/share/mascot`.
