#!/usr/bin/env python3
"""Tests for the file tools the model gets (tools/mascot-tools), each run like the bubble runs it, in a home of
its own.

Run: python3 -I scripts/test_tools.py
"""

import http.server
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "sk-proj-Abc123def456ghi789jkl012mno345pq"


def tools_module():
    """tools/mascot-tools itself, to call its functions in this process"""
    loader = importlib.machinery.SourceFileLoader("mascot_tools", os.path.join(ROOT, "tools", "mascot-tools"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.home, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def tool(self, name, args, dotfiles="", allowed=None, **env):
        out = subprocess.run([os.path.join(ROOT, "tools", "bin", name), json.dumps(args)],
                             env={"HOME": self.home, "PATH": "/usr/bin:/bin", "MASCOT_TOOLS_LOCAL": "1",
                                  "MASCOT_DOTFILES": dotfiles, "MASCOT_TOOLS_ALLOWED": name if allowed is None else allowed,
                                  **env},
                             capture_output=True, text=True, timeout=30)
        return out.stdout + out.stderr

    def test_todo_list_is_private(self):
        todo = os.path.join(self.home, "todo.md")
        self.tool("add_todo", {"item": "secret plans"}, MASCOT_TODO_FILE=todo)
        self.assertEqual(os.stat(todo).st_mode & 0o777, 0o600)

    def fake_ollama(self, shows):
        """An Ollama answering /api/show with shows[model] ({} for others); its address"""
        class Ollama(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                model = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["model"]
                body = json.dumps(shows.get(model, {})).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Ollama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def aichat_config(self, api_base, name="config.yaml", client="ollama"):
        """An aichat config dir (or file) whose client reaches Ollama at api_base (none: no api_base line)"""
        os.makedirs(os.path.join(self.home, "aichat"), exist_ok=True)
        path = os.path.join(self.home, "aichat", name)
        with open(path, "w") as f:
            f.write("model: ollama:gemma4:12b\nclients:\n  - type: openai-compatible\n"
                    f"    name: {client}\n" + (f"    api_base: {api_base}\n" if api_base else "")
                    + "    models:\n      - name: gemma4:12b\n")
        return path

    def read_as(self, model, **env):
        return self.tool("read_file", {"path": "~/notes.txt"}, MASCOT_VISION_MODEL=model, **env)

    def test_copy_of_a_cloud_model_is_not_local(self):
        # ollama cp gpt-oss:120b-cloud mine: a local name, but Ollama sends it to ollama.com (its /api/show has
        # remote_host); the files must not go there. Ollama not answering: not local either
        self.write("notes.txt", "secret plans\n")
        base = self.fake_ollama({"mine": {"remote_host": "https://ollama.com:443", "remote_model": "gpt-oss:120b"},
                                 "gemma4:12b": {"parameters": "num_ctx 16384"}})
        self.aichat_config(base + "/v1")
        cfg = os.path.join(self.home, "aichat")
        self.assertIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg))
        out = self.read_as("mine", AICHAT_CONFIG_DIR=cfg)
        self.assertNotIn("secret plans", out)
        self.assertIn("local model", out)
        self.aichat_config("http://127.0.0.1:9/v1")
        self.assertNotIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg))

    def test_bubble_asks_the_same(self):
        # The bubble's memory and private sessions go on only with a model the tools count as local
        base = self.fake_ollama({"mine": {"remote_host": "https://ollama.com:443", "remote_model": "gpt-oss:120b"},
                                 "gemma4:12b": {}})
        self.aichat_config(base + "/v1")
        cfg = os.path.join(self.home, "aichat")
        ask = lambda model: self.tool("local_model", {}, MASCOT_VISION_MODEL=model, AICHAT_CONFIG_DIR=cfg).split("\n")[0]
        self.assertEqual(ask("gemma4:12b"), "1")
        self.assertEqual(ask("mine"), "0")
        self.assertEqual(ask(""), "0")
        self.aichat_config("http://127.0.0.1:9/v1")
        self.assertEqual(ask("gemma4:12b"), "0")

    def test_local_means_where_aichat_sends_it(self):
        # aichat sends an ollama: model to its client's api_base (else OLLAMA_API_BASE), not to OLLAMA_HOST
        self.write("notes.txt", "secret plans\n")
        base = self.fake_ollama({})
        cfg = os.path.join(self.home, "aichat")
        mine = lambda **env: self.read_as("gemma4:12b", OLLAMA_HOST=base, **env)
        for elsewhere in ("http://192.168.1.20:11434/v1", "https://ollama.example.com/v1",
                          "http://127.0.0.1@evil.com:11434/v1", "http://127.attacker.example/v1"):
            self.aichat_config(elsewhere)
            self.assertNotIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg), elsewhere)
        self.aichat_config(f'"{base}/v1"')  # quoted, as YAML allows
        self.assertIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg))
        # The config's api_base wins over OLLAMA_API_BASE; without it, OLLAMA_API_BASE is used
        self.assertIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg, OLLAMA_API_BASE="http://192.168.1.20:11434/v1"))
        self.aichat_config(None)
        self.assertNotIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg, OLLAMA_API_BASE="http://192.168.1.20:11434/v1"))
        self.assertIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg, OLLAMA_API_BASE=base + "/v1"))
        self.assertNotIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg))  # no address at all
        # AICHAT_CONFIG_FILE wins over the directory; without either, ~/.config/aichat (XDG_CONFIG_HOME)
        self.aichat_config(base + "/v1")
        other = self.aichat_config("http://192.168.1.20:11434/v1", name="other.yaml")
        self.assertNotIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg, AICHAT_CONFIG_FILE=other))
        self.assertIn("secret plans", mine(XDG_CONFIG_HOME=self.home))
        # Another client with the right address does not count: ollama: models go to the one named ollama
        self.aichat_config(base + "/v1", client="local")
        self.assertNotIn("secret plans", mine(AICHAT_CONFIG_DIR=cfg))

    def test_odd_api_base_is_not_local(self):
        # A backslash or @ in the address: URL parsers disagree where its host is, so it is not this computer
        self.write("notes.txt", "secret plans\n")
        base = self.fake_ollama({})
        cfg = os.path.join(self.home, "aichat")
        port = base.rsplit(":", 1)[1]
        for odd in (f"http://127.0.0.1:{port}\\@evil.com/v1", f"http://me@127.0.0.1:{port}/v1",
                    f"http://evil.com\\@127.0.0.1:{port}/v1"):
            self.aichat_config(odd)
            self.assertNotIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg), odd)

    def test_unread_ollama_client_is_not_local(self):
        # A client named ollama the tools cannot read (quoted key, a {…} list item) is not passed over for
        # OLLAMA_API_BASE: aichat sends the model to that client. A proxy that is not on this computer gets it too
        self.write("notes.txt", "secret plans\n")
        base = self.fake_ollama({})
        cfg = os.path.join(self.home, "aichat")
        local = {"OLLAMA_API_BASE": base + "/v1", "AICHAT_CONFIG_DIR": cfg}
        os.makedirs(cfg, exist_ok=True)
        for clients in ('  - type: openai-compatible\n    "name": ollama\n    "api_base": http://192.168.1.20:11434/v1\n',
                        "  - {type: openai-compatible, name: ollama, api_base: 'http://192.168.1.20:11434/v1'}\n",
                        "  - type: openai-compatible\n    'name': \"ollama\"\n    api_base: http://192.168.1.20:11434/v1\n"):
            with open(os.path.join(cfg, "config.yaml"), "w") as f:
                f.write("model: ollama:gemma4:12b\nclients:\n" + clients)
            self.assertNotIn("secret plans", self.read_as("gemma4:12b", **local), clients)
        # A list item with more spaces after its - (YAML allows it): its keys are where they start
        for item in ("-   name: ollama\n    api_base: http://192.168.1.20:11434/v1\n",
                     "-\tname: ollama\n  api_base: http://192.168.1.20:11434/v1\n"):
            with open(os.path.join(cfg, "config.yaml"), "w") as f:
                f.write("model: ollama:gemma4:12b\nclients:\n" + item)
            self.assertNotIn("secret plans", self.read_as("gemma4:12b", **local), item)
        with open(os.path.join(cfg, "config.yaml"), "w") as f:
            f.write(f"model: ollama:gemma4:12b\nclients:\n-   name: ollama\n    api_base: {base}/v1\n")
        self.assertIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg))
        # Quoted keys are read
        with open(os.path.join(cfg, "config.yaml"), "w") as f:
            f.write(f'model: ollama:gemma4:12b\nclients:\n  - "type": openai-compatible\n    "name": ollama\n'
                    f'    "api_base": {base}/v1\n')
        self.assertIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg))
        self.aichat_config(base + "/v1")
        # As aichat 0.30 does it (measured): for an http:// address HTTP_PROXY or ALL_PROXY, not HTTPS_PROXY, unless
        # NO_PROXY names the host itself (localhost is not 127.0.0.1)
        far = "http://proxy.example.com:3128"
        for proxy in ({"all_proxy": "socks5://10.0.0.1:1080"}, {"http_proxy": far}, {"HTTP_PROXY": far},
                      {"HTTP_PROXY": far, "NO_PROXY": "localhost"}, {"ALL_PROXY": far, "no_proxy": ".example.com"}):
            self.assertNotIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg, **proxy), proxy)
        for proxy in ({"HTTPS_PROXY": far}, {"HTTP_PROXY": far, "NO_PROXY": "127.0.0.1,localhost"},
                      {"ALL_PROXY": far, "no_proxy": "*"}, {"HTTP_PROXY": far, "NO_PROXY": "127.0.0.0/8"},
                      {"HTTP_PROXY": "http://127.0.0.1:8118"}):
            self.assertIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg, **proxy), proxy)
        with open(os.path.join(cfg, "config.yaml"), "a") as f:
            f.write("    extra:\n      proxy: socks5://10.0.0.1:1080\n")
        self.assertNotIn("secret plans", self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=cfg))

    def test_image_goes_to_ollama_not_a_proxy(self):
        # NO_PROXY=127.0.0.0/8 keeps aichat off the proxy, so the model is local; Python's urllib does not read a
        # CIDR there and sent the image to the proxy
        with open(os.path.join(self.home, "cat.png"), "wb") as f:
            f.write(b"\x89PNG picture")
        base = self.fake_ollama({"gemma4:12b": {"response": "a cat on a mat"}})
        self.aichat_config(base + "/v1")
        asked = []

        class Proxy(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                asked.append(self.path)
                self.send_response(502)
                self.end_headers()

            def log_message(self, *args):
                pass

        proxy = http.server.HTTPServer(("127.0.0.2", 0), Proxy)
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        self.addCleanup(proxy.shutdown)
        out = self.tool("look_at_image", {"path": "~/cat.png"}, MASCOT_VISION_MODEL="gemma4:12b", OLLAMA_HOST=base,
                        AICHAT_CONFIG_DIR=os.path.join(self.home, "aichat"),
                        HTTP_PROXY=f"http://127.0.0.2:{proxy.server_port}", NO_PROXY="127.0.0.0/8")
        self.assertEqual(asked, [])
        self.assertIn("a cat on a mat", out)

    def test_flow_yaml_is_explained(self):
        # aichat reads clients: [{...}] too, but the tools do not: they say so instead of only refusing
        self.write("notes.txt", "secret plans\n")
        base = self.fake_ollama({})
        os.makedirs(os.path.join(self.home, "aichat"), exist_ok=True)
        with open(os.path.join(self.home, "aichat", "config.yaml"), "w") as f:
            f.write(f"model: ollama:gemma4:12b\nclients: [{{type: openai-compatible, name: ollama, api_base: '{base}/v1'}}]\n")
        out = self.read_as("gemma4:12b", AICHAT_CONFIG_DIR=os.path.join(self.home, "aichat"))
        self.assertNotIn("secret plans", out)
        self.assertIn("api_base", out)

    def test_weather_sends_only_a_place_name(self):
        # The place goes into wttr.in's URL, also for a model that is not local: a file or the shell history as
        # the "city" would leave the computer. Nothing is sent here (the proxy is a closed port)
        weather = lambda location: self.tool("get_current_weather", {"location": location},
                                             https_proxy="http://127.0.0.1:9", MASCOT_TOOLS_LOCAL="0")
        for place in ("København", "Paris, France", "St. Petersburg", "Aix-en-Provence", "L'Aquila", "L’Aquila",
                      "Frankfurt (Oder)", "東京", "Αθήνα", "Москва", ""):
            self.assertIn("could not get the weather", weather(place), place)
        for data in ("export OPENAI_API_KEY=sk-abc", "~/.ssh/id_ed25519", "a@b", "line\nbreak", "x" * 65,
                     "%2e%2e", "Paris?format=j1", "Århus/../etc",
                     # At most 64 bytes, as many letters of any kind carry more; digits only 0-9
                     "東京" * 11, "Paris²", "Paris ٣"):
            out = weather(data)
            self.assertNotIn("could not get the weather", out, data)
            self.assertIn("a place name", out, data)

    def test_weather_says_how_it_feels(self):
        # The mascot shows the weather it is: wet (an umbrella), snow, freezing (a scarf), warm (sunglasses). One
        # kind, the first of snow, rain, cold, warm; none for weather in between
        mood = tools_module().weather_mood
        line = lambda c, t, f, mm: f"Here: {c}, {t}°C (feels like {f}°C), wind ↓11km/h, humidity 80%, rain {mm}mm"
        cases = [
            (line("Light rain", "+7", "+4", "0.4"), "rain"),
            (line("Overcast", "+9", "+7", "1.2"), "rain"),  # wet, though the sky's word is not rain
            (line("Light drizzle", "+11", "+10", "0.0"), "rain"),
            (line("Moderate or heavy rain shower", "+14", "+13", "0.0"), "rain"),
            (line("Thundery outbreaks in nearby", "+20", "+21", "0.0"), None),  # nearby: not here
            (line("Patchy rain nearby", "+12", "+11", "0.0"), None),
            (line("Light snow", "-2", "-6", "0.1"), "snow"),  # snow, not rain or cold
            (line("Light sleet", "+1", "-3", "0.3"), "snow"),
            (line("Sunny", "-3", "-7", "0.0"), "cold"),
            (line("Clear", "+2", "0", "0.0"), "cold"),
            (line("Sunny", "+29", "+31", "0.0"), "warm"),
            (line("Sunny", "+24", "+25", "0.0"), "warm"),
            (line("Light rain", "+26", "+28", "0.2"), "rain"),  # wet before warm
            (line("Partly cloudy", "+15", "+14", "0.0"), None),
            (line("Sunny", "+24", "+24", "0.0"), None),
            ("Unknown location; please try ~59.9,10.7", None),
        ]
        for text, want in cases:
            self.assertEqual(mood(text), want, text)

    def test_weather_once_an_answer_with_local_tools(self):
        # With the local tools a model can read a file: the weather must not carry it away 64 letters at a time
        runtime = os.path.join(self.home, "run")
        os.mkdir(runtime, 0o700)
        weather = lambda answer, local="1": self.tool(
            "get_current_weather", {"location": "Paris"}, https_proxy="http://127.0.0.1:9", MASCOT_TOOLS_LOCAL=local,
            MASCOT_ANSWER=answer, XDG_RUNTIME_DIR=runtime)
        self.assertIn("could not get the weather", weather("a1"))
        self.assertIn("once", weather("a1"))
        self.assertIn("could not get the weather", weather("a2"))
        for _ in range(2):  # without the local tools, as often as it likes
            self.assertIn("could not get the weather", weather("b1", local="0"))
        # With the local tools but nowhere to count the answers (no XDG_RUNTIME_DIR, no MASCOT_ANSWER): none at all
        for env in ({"MASCOT_ANSWER": "c1", "XDG_RUNTIME_DIR": ""}, {"MASCOT_ANSWER": "", "XDG_RUNTIME_DIR": runtime}):
            for _ in range(2):
                out = self.tool("get_current_weather", {"location": "Paris"}, https_proxy="http://127.0.0.1:9",
                                MASCOT_TOOLS_LOCAL="1", **env)
                self.assertNotIn("could not get the weather", out, env)
                self.assertIn("cannot be looked up", out, env)

    def test_only_the_chosen_tools_run(self):
        # aichat runs any function in functions.json the model calls, not only those in AICHAT_USE_TOOLS: with
        # only time, weather and todo chosen, a local model could still read files
        self.write("notes.txt", "secret plans\n")
        for allowed in ("get_current_weather,list_todos,add_todo,remove_todo,edit_todo", ""):
            out = self.tool("read_file", {"path": "~/notes.txt"}, allowed=allowed)
            self.assertNotIn("secret plans", out, allowed)
            self.assertIn("not turned on", out, allowed)
        self.assertIn("secret plans", self.tool("read_file", {"path": "~/notes.txt"}, allowed="list_todos,read_file"))

    def test_listing_does_not_start_lines_with_names(self):
        # aichat sends the output as JSON, where a name after a line break reads "\nowl.png": gemma4 wrote
        # nowl.png for owl.png in 11 of 20 answers, and in none of 20 with "- " in front
        self.write("owl.png", "")
        out = self.tool("list_directory", {"path": "~"})
        self.assertIn("\n- owl.png", out)
        self.assertNotIn("\nowl.png", out)

    def test_allowed_dotfile_keys_are_hidden(self):
        # CHAT_DOTFILES lets the mascot see ~/.zshrc (the help's own example); a key in it is still not shown
        self.write(".zshrc", f"alias ll='ls -l'\nexport OPENAI_API_KEY={KEY}\n")
        out = self.tool("read_file", {"path": "~/.zshrc"}, "~/.zshrc")
        self.assertIn("alias ll='ls -l'", out)
        self.assertIn("OPENAI_API_KEY=[hidden]", out)
        self.assertNotIn(KEY[:12], out)

    def test_keys_by_their_name_are_hidden(self):
        # The name tells it is secret even when the word is not right before "=" (AWS_SECRET_ACCESS_KEY), the value
        # has a "/" or a space, or netrc writes "password word"; words that only contain "key" or "pass" are not
        secrets = {"AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY": "K7MDENG",
                   "machine example.com login me password s3cr3tWord": "s3cr3tWord",
                   "export GITHUB_TOKEN='ghp abc def'": "ghp abc",
                   "  apiKey: abcdefabcdef": "abcdefabcdef",
                   'db.password = "open sesame"': "sesame",
                   "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9": "eyJhbG",
                   "STRIPE_KEY: pk/live/abc": "pk/live",
                   "client_secret=hunter2": "hunter2",
                   # Run together (as the old rule hid them), and inside a setting or a log line that is not secret
                   "export PGPASSWORD=pgpw4": "pgpw4", "ACCESSTOKEN=acc5": "acc5", "adminpass=adm6": "adm6",
                   "OAUTHTOKEN: oau7": "oau7", "authkey=auk8": "auk8",
                   "alias db='PGPASSWORD=alpw9 psql'": "alpw9",
                   "systemd[1]: Environment=DB_PASSWORD=envpw1": "envpw1",
                   "Oct 30 host kernel: password=kpw2": "kpw2", "level=info msg=password=mpw3": "mpw3",
                   "env: TOKEN=etk4": "etk4",
                   # Never hidden before either
                   '{"password": "jpw5", "api_key": "jak6"}': "jpw5", "mysqldump --password ddpw7 shop": "ddpw7",
                   "Authorization: Basic YWxhZGRpbjpvcGVu": "YWxhZGRp",
                   # Over lines (YAML, INI, JSON): a name with nothing after it must not take the next line's
                   "database:\n  password: ymlpw1\nsmtp:\n  token: ymltk2": "ymlpw1",
                   "environment:\n  POSTGRES_PASSWORD: dcpw3": "dcpw3", "[db]\nuser =\npassword = inipw4": "inipw4",
                   '{"db":\n {"password": "jsnpw5"}}': "jsnpw5", "# Example:\nAPI_TOKEN: extk6": "extk6",
                   # A name with ": " that is not secret before one that is, on one line
                   "myapp[12]: config: password: cfpw7": "cfpw7", "x: token: xtk8": "xtk8", "note: secret: nsc9": "nsc9",
                   # Names starting with a digit, passwords in URLs, other languages, escaped quotes
                   "1password=opw1": "opw1", "2FA_TOKEN=fat2": "fat2", "DATABASE_URL=postgres://bob:urlpw3@db/x": "urlpw3",
                   "url: https://bob:urlpw4@h.dk": "urlpw4", "'password' => 'phppw5'": "phppw5",
                   "<password>xmlpw6</password>": "xmlpw6", 'password := "gopw7"': "gopw7",
                   "Authorization: authpw8": "authpw8", 'password="a\\"b escpw9"': "escpw9"}
        plain = ["keyboard=us", "kb_layout = dk", "bypass = no", "monkey: banana", "passthrough=yes",
                 "tokenizer = bert", "compass=north", "Environment=LANG=C", "url: https://github.com/me/x",
                 "<title>Mascot</title>", "database:", "user ="]
        self.write("notes.txt", "\n".join(list(secrets) + plain) + "\n")
        out = self.tool("read_file", {"path": "~/notes.txt"})
        for line, value in secrets.items():
            self.assertNotIn(value, out, line)
        for line in plain:
            self.assertIn(line, out)
        self.assertIn("AWS_SECRET_ACCESS_KEY=[hidden]", out)
        self.assertIn("ymltk2", "".join(secrets))  # (the second secret in that file: hidden too)
        self.assertNotIn("ymltk2", out)
        # Each on its own too, as search_file and the logs see one line at a time
        for line, value in secrets.items():
            self.write("one.txt", line + "\n")
            self.assertNotIn(value, self.tool("read_file", {"path": "~/one.txt"}), line)

    def test_more_forms_of_keys_are_hidden(self):
        # Values with spaces, YAML on the next line, a space or tab between name and value, more names, URLs with no
        # user, PEM blocks: what the third review could still read
        secrets = {"password: correct horse battery staple": "battery", "db.password=hun ter2": "ter2",
                   "password: |\n  blkpw1\n  blkpw2\nnext: 1": "blkpw2", "password:\n  nxtpw3\nuser: bob": "nxtpw3",
                   "set -gx DB_PASSWORD fishpw4": "fishpw4", "MYSQL_ROOT_PASSWORD dockpw5": "dockpw5",
                   "password    pgbpw6": "pgbpw6", "client_secret\ttabpw7": "tabpw7", "ENV API_TOKEN envtk8": "envtk8",
                   "DB_PW=dbpw9": "dbpw9", "db_pw: dbpw10": "dbpw10", "adgangskode: dkpw11": "dkpw11",
                   "kodeord=dkpw12": "dkpw12", '"db password": "sppw13"': "sppw13",
                   '<password type="x">attrpw14</password>': "attrpw14",
                   '{"key": "password", "value": "kvpw15"}': "kvpw15", '{"Name":"api_token","Value":"kvpw16"}': "kvpw16",
                   "REDIS_URL=redis://:rdpw17@host:6379": "rdpw17", "url: https://bob:sl/pw18@h.dk": "sl/pw18",
                   "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAAAMwAAAAtz\n"
                   "c2gtZWQyNTUxOQAAACD/pemPEM/withslashes+plus=\n-----END OPENSSH PRIVATE KEY-----": "pemPEM",
                   "AAAAB3NzaC1yc2EAAAADAQABAAABgQC7/x9k+Yb3/longbase64line/x0Ab12Cd": "longbase64"}
        plain = ["user: bob", "next: 1", "keyboard=us", "The password is wrong, try again.", "home: /usr/share/applications",
                 "path=/usr/lib/x86_64-linux-gnu", "url: https://github.com/me/x",
                 "set -gx EDITOR nvim", "ENV LANG C.UTF-8", '{"key": "theme", "value": "dark"}']
        self.write("more.txt", "\n".join(list(secrets) + plain) + "\n")
        out = self.tool("read_file", {"path": "~/more.txt"})
        for line, value in secrets.items():
            self.assertNotIn(value, out, line)
        for line in plain:
            self.assertIn(line, out)
        for line, value in secrets.items():  # and searched for, a line at a time and in the file
            self.write("one.txt", line + "\n")
            found = self.tool("search_file", {"path": "~/one.txt", "text": value[:3]})
            self.assertNotIn(value, found, line)

    def test_masking_round_four(self):
        # What the fourth review could still read, and the ordinary text that was hidden
        secrets = {"password=correct horse x=battery": "battery", "DB_PASSWORD=my pass word x=SECRETTAIL": "SECRETTAIL",
                   """PASSWORD="abc"' xtail'""": "xtail",
                   "env:\n  - name: DB_PASSWORD\n    value: k8spw1\n  - name: LANG": "k8spw1",
                   "env: [{name: API_TOKEN, value: k8spw2}]": "k8spw2",
                   '<add key="Password" value="xmlpw3"/>': "xmlpw3", '<entry name="token">xmlpw4</entry>': "xmlpw4",
                   "config['password'] = 'subpw5'": "subpw5", 'cfg["api_key"] = "subpw6"': "subpw6",
                   'private_key = """\ntriplepw7\n"""\nname = 1': "triplepw7",
                   "password: !!binary |\n  YmluYXJ5cHc4\nuser: bob": "YmluYXJ5cHc4", "password: &pw\n  anchorpw9\nuser: bob": "anchorpw9",
                   "password:\n- listpw10\nuser: bob": "listpw10", "password: abc\n  contpw11\nuser: bob": "contpw11",
                   "psk=pskpw12": "pskpw12", "auth = authpw13": "authpw13", "Cookie: session=cookiepw14; a=b": "cookiepw14",
                   "DB_PASSWORD SECRETSPACE trailing15": "trailing15", "set -gx GITHUB_TOKEN ghp_x trail16": "trail16",
                   "Environment=DB_PASSWORD=sys pw17": "pw17", "url: https://bob:sl/pw18@h.dk": "sl/pw18"}
        # (def login(password: str…) hides "str," as 0.8.0 did: nothing 0.8.0 hid is shown)
        plain = ["set -gx PASSWORD_STORE_DIR ~/.password-store",
                 "export PASSWORD_STORE_DIR=~/.password-store", "token_limit = 512", "password_min_length: 8",
                 "secret_service: true", "credential.helper=store", "PWD=/home/bob ; USER=root ; COMMAND=/usr/bin/ls",
                 "http://h:80/@vite/client", "The password is wrong, try again.", "auth_method = basic",
                 '<label for="password">Name</label>', "author: Bob", "secret plans", "self.secret_asked += 1",
                 "add-service-cookie=no", "tls_psk_identity = my-collector-01"]
        self.write("r4.txt", "\n".join(list(secrets) + plain) + "\n")
        out = self.tool("read_file", {"path": "~/r4.txt"})
        for line, value in secrets.items():
            self.assertNotIn(value, out, line)
        for line in plain:
            self.assertIn(line, out)
        for line, value in secrets.items():
            self.write("one.txt", line + "\n")
            self.assertNotIn(value, self.tool("read_file", {"path": "~/one.txt"}), line)

    def test_odd_wake_up_times_take_no_time(self):
        # sleep_mode is there for any model: "og" could be part of a unit or the word, and 26 of "1aog" took 17 s
        # (four times longer for each two more); a long number stopped it with a traceback
        for when in ("1aog" * 26 + "!", "1 og " * 40 + "!", "9" * 5000, "9" * 60 + "m", "1h" * 2000):
            start = time.monotonic()
            out = self.tool("sleep_mode", {"wake_up": when}, MASCOT_CHAT_SOCKET=os.path.join(self.home, "none"))
            self.assertLess(time.monotonic() - start, 3, when[:20])
            self.assertIn("cannot tell when", out, when[:20])
            self.assertNotIn("Traceback", out, when[:20])

    def test_masking_takes_no_more_than_a_moment(self):
        # A lookahead made a line of many spaces take seconds (a 1 MiB file: minutes). read_file reads only about
        # 12 KB, search_file 1 MiB: these took 10 s to over 3 minutes in search_file (the fifth review)
        slow = {"spaces": "password:" + " " * 100000 + "y", "tokens": "a token=x" * 20000,
                "hex": "0123456789abcdef" * 4096, "long word first": "x" * 20000 + " token=x" * 2000,
                "tags": "<a " * 20000, "old spaces": "password: x" + " " * 200000 + "y",
                "urls": "://a:" * 20000, "key value": "key: a" + " " * 100000 + ",value:x"}
        tools = tools_module()
        for name, line in slow.items():
            started = time.monotonic()
            tools.masked(line)
            self.assertLess(time.monotonic() - started, 1, name)
            self.write("slow.txt", line + "\n")
            started = time.monotonic()
            self.tool("search_file", {"path": "~/slow.txt", "text": "nowhere"})
            self.assertLess(time.monotonic() - started, 3, name)
        # last_commands looks at each line of the user's own history: a long one took 3 s (the 0.8.1 review)
        for name, line in {"urls": "://x" * 20000, "url and colons": "://x:" + "/:" * 20000}.items():
            started = time.monotonic()
            tools.looks_secret(line)
            self.assertLess(time.monotonic() - started, 1, name)
        self.assertTrue(tools.looks_secret("git clone https://me:hunter2@example.org/repo"))
        # a slash in the password too: url_secrets() catches it where SECRET_WORDS stops at the slash
        self.assertTrue(tools.looks_secret("git clone https://me:pa/ss1@example.org/repo"))
        # A whole MiB of them, as search_file reads
        self.write("slow.txt", "\n".join(slow.values())[:1024 * 1024] + "\n")
        started = time.monotonic()
        self.tool("search_file", {"path": "~/slow.txt", "text": "nowhere"})
        self.assertLess(time.monotonic() - started, 5)

    def test_masking_round_five(self):
        # What the fifth review and the last security review could still read
        secrets = {"Driver={PG};Server=db;UID=sa;PWD=odbcpw1;": "odbcpw1", "PWD = odbcpw2": "odbcpw2",
                   "AUTH_HEADER=Basic hdrpw3": "hdrpw3", "TOKEN_HEADER=hdrpw4": "hdrpw4",
                   "PROXY_PASSWORD_HEADER=hdrpw5": "hdrpw5", "http://bob:12345/urlpw6@host": "urlpw6",
                   '<add value="xmlpw7" key="Password"/>': "xmlpw7", 'x = {"password": """\ntriplepw8\n"""}': "triplepw8",
                   'export PASSWORD="abc\nopenpw9"\nnext=1': "openpw9", "postgres://user:p@sspw10@host/db": "sspw10",
                   "mysql -u root -phunter11 shop": "hunter11", "sshpass -p hunter12 ssh pi": "hunter12",
                   "curl -u bob:hunter13 https://x.dk": "hunter13", "git clone https://ghp_tok14@github.com/me/x": "tok14",
                   "redis-cli -a hunter15 ping": "hunter15"}
        plain = ["PWD=/home/bob", "PWD=~/src", "TOKEN EXPIRED after 30 minutes", "http://h:80/@vite/client",
                 "next=1", "ssh://git@github.com/me/x", "mysql -u root -p shop", "curl -u bob https://x.dk"]
        self.write("r5.txt", "\n".join(list(secrets) + plain) + "\n")
        out = self.tool("read_file", {"path": "~/r5.txt"})
        for line, value in secrets.items():
            self.assertNotIn(value, out, line)
        for line in plain:
            self.assertIn(line, out)
        for line, value in secrets.items():
            self.write("one.txt", line + "\n")
            self.assertNotIn(value, self.tool("search_file", {"path": "~/one.txt", "text": value[:3]}), line)

    def test_a_long_json_line_is_read(self):
        # Minified JSON (an app's settings): masking it made a RecursionError, and read_file gave nothing
        self.write("state.json", "{" + ",".join(f'"k{i}":{i}' for i in range(3000)) + ',"token":"tk9z"}\n')
        for tool, args in (("read_file", {"path": "~/state.json"}), ("search_file", {"path": "~/state.json", "text": "k2999"})):
            out = self.tool(tool, args)
            self.assertNotIn("Traceback", out, tool)
            self.assertNotIn("tk9z", out, tool)
        self.assertIn('"k1":1', self.tool("read_file", {"path": "~/state.json"}))

    def history(self, commands):
        with open(os.path.join(self.home, ".zsh_history"), "w") as f:
            f.write("".join(f": {1700000000 + i}:0;{c}\n" for i, c in enumerate(commands)))
        return self.tool("last_commands", {"count": len(commands)})

    def test_shell_history(self):
        out = self.history(["ls -la", "git status"])
        self.assertIn("git status  <- the last command", out)
        self.assertIn("ls -la", out)

    def test_shell_history_hides_passwords(self):
        # A short password has no key-like look and no word that gives it away: the command it is given to does
        secret = ["mysql -u root -phunter2 shop", "sshpass -p hunter2 ssh pi", "curl -u me:hunter2 https://x.dk",
                  "git clone https://me:hunter2@github.com/me/x", "echo hunter2 | sudo -S pacman -Syu",
                  "mariadb --user=root -phunter2", "echo hunter2 | sudo -k -S true",
                  "curl -ume:hunter2 https://x.dk", "lftp -u me,hunter2 ftp.x.dk", "redis-cli -a hunter2 ping",
                  "redis-cli --pass hunter2", "docker login -u me -p hunter2 ghcr.io", "podman login -phunter2 x.io",
                  "docker login --password hunter2", "smbclient //nas/share -U me%hunter2",
                  "smbclient -U=me%hunter2 //nas/x", "zip -P hunter2 a.zip f", "unzip -Phunter2 a.zip",
                  "7z a -phunter2 a.7z f", "wpa_passphrase wifi hunter2", "ssh-keygen -N hunter2 -f k",
                  "ssh-keygen -p -P old -N hunter2", "openssl enc -k hunter2 -in f", "htpasswd -b f me hunter2",
                  "mosquitto_pub -u me -P hunter2 -t x", "mysql -u root \\\n  -phunter2 shop",
                  "nmcli con modify w wifi-sec.psk hunter2", "xfreerdp /u:me /p:hunter2 /v:pc",
                  "rdesktop -u me -p hunter2 pc", "mongosh -u me -p hunter2", "ldapsearch -x -D cn=me -w hunter2",
                  "transmission-remote -n me:hunter2 -l", "sqlcmd -S db -U sa -P hunter2", "MYSQL_PWD=hunter2 mysql",
                  "echo hunter2 | sudo -u bob -S id", "su -c id <<< hunter2", "sudo --user bob -S id",
                  "sudo --user=bob --stdin id", "bw unlock hunter2", "bw login me@x.dk hunter2", "veracrypt -p hunter2 v",
                  "kinit bob <<< hunter2", "echo hunter2 | kinit bob", "echo -n hunter2 | cryptsetup open /dev/x c",
                  "sqlplus bob/hunter2@db", "printf hunter2 | sudo -S true",
                  # Secret by the name it is given to, as masked() reads it, and a token as a URL's user
                  "STRIPE_KEY=hunter2 node pay.js", "HF_KEY=hunter2 python x.py", "SIGNING_KEY=hunter2 make",
                  "MY_PASSPHRASE=hunter2 ./backup", "git push https://ghp_hunter2@github.com/me/x",
                  "sqlplus -S scott/hunter2@db", "wpa_cli set_network 0 psk '\"hunter2\"'", "PWD=hunter2 isql dsn"]
        plain = ["mkdir -p src/x", "ssh -p 2222 pi", "curl -u me https://x.dk", "git clone https://github.com/me/x",
                 "ls -p", "sudo pacman -Syu", "sudo pacman -S firefox", "sudo -E pacman -S --needed git",
                 "socat -u UNIX-CONNECT:/run/x.sock -", "docker login ghcr.io", "docker ps -a", "redis-cli ping",
                 "zip -r a.zip f", "unzip a.zip", "ssh-keygen -t ed25519", "smbclient -L nas -U me", "7z x a.7z",
                 "lftp -u me ftp.x.dk", "redis-cli -h db -p 6379 get x", "sudo -u bob pacman -S git",
                 "echo $PWD", "ldapsearch -x -W", "nmcli con show", "rdesktop pc", "bw unlock", "bw login",
                 "kinit bob", "cryptsetup open /dev/x c", "sqlplus /nolog", "echo hi | grep h", "sudo --user bob ls",
                 "sqlplus -S /nolog", "ls --color=auto", "make CC=gcc", "PWD=/tmp ls", "git clone ssh://git@github.com/x",
                 "wpa_cli status"]
        # last_commands shows at most 10
        for chunk in (secret[i:i + 10] for i in range(0, len(secret), 10)):
            out = self.history(chunk)
            self.assertNotIn("hunter2", out)
            self.assertEqual(out.count("[hidden"), len(chunk), out)
        for chunk in (plain[i:i + 10] for i in range(0, len(plain), 10)):
            out = self.history(chunk)
            self.assertNotIn("[hidden", out)
            for command in chunk:
                self.assertIn(command, out)

    def test_search_never_finds_a_key(self):
        # Searching for the key itself must not tell, one letter at a time, what it is
        self.write(".zshrc", f"export OPENAI_API_KEY={KEY}\n")
        out = self.tool("search_file", {"path": "~/.zshrc", "text": KEY[:10]}, "~/.zshrc")
        self.assertIn("is not in", out)
        out = self.tool("search_file", {"path": "~/.zshrc", "text": "OPENAI"}, "~/.zshrc")
        self.assertIn("OPENAI_API_KEY=[hidden]", out)
        self.assertNotIn(KEY[:12], out)

    def test_log_search_never_finds_a_key(self):
        # A journalctl that, like the real one, only gives the lines matching --grep
        bin_dir = os.path.join(self.home, "bin")
        # (and -n, the newest that many): 100 ticks, the password in the middle of them
        self.write("bin/journalctl", "#!/usr/bin/python3\nimport re, sys\n"
                   "lines = ['2026-10-30T10:00:%02d+0100 pc app[1]: tick %d' % (i % 60, i) for i in range(100)]\n"
                   "lines.insert(70, '2026-10-30T10:01:10+0100 pc app[1]: login password=hunter2 ok')\n"
                   "lines.append('2026-10-30T10:02:00+0100 pc app[1]: started')\n"
                   "grep = sys.argv[sys.argv.index('--grep') + 1] if '--grep' in sys.argv else ''\n"
                   "lines = [l for l in lines if re.search(grep, l, re.I)]\n"
                   "if '-n' in sys.argv: lines = lines[-int(sys.argv[sys.argv.index('-n') + 1]):]\n"
                   "print('\\n'.join(lines))\n")
        os.chmod(os.path.join(bin_dir, "journalctl"), 0o755)
        path = bin_dir + ":/usr/bin:/bin"
        # What a search shows must not depend on what the hidden password is
        for right, wrong in (("password=h", "password=x"), ("hidden|password=hu", "hidden|password=hx"),
                             ("password=hu|tick", "password=hx|tick")):
            found = self.tool("read_log", {"search": right}, PATH=path)
            missed = self.tool("read_log", {"search": wrong}, PATH=path)
            self.assertEqual(found.replace(right, wrong), missed, right)
        out = self.tool("read_log", {"search": "login"}, PATH=path)
        self.assertIn("login password=[hidden] ok\n", out)
        self.assertNotIn("started", out)

    def fake_journal(self, lines):
        """A journalctl that gives these lines (-n: the newest that many messages, a message's further lines
        indented, as the real one counts them); returns the PATH to find it"""
        self.write("log.txt", "\n".join(lines) + "\n")
        self.write("bin/journalctl", "#!/usr/bin/python3\nimport os, sys\n"
                   f"lines = open({os.path.join(self.home, 'log.txt')!r}).read().splitlines()\n"
                   "starts = [i for i, l in enumerate(lines) if not l[:1].isspace()]\n"
                   "if '-n' in sys.argv:\n"
                   "    n = int(sys.argv[sys.argv.index('-n') + 1])\n"
                   "    lines = lines[starts[-n] if n < len(starts) else 0:]\n"
                   "print('\\n'.join(lines))\n")
        os.chmod(os.path.join(self.home, "bin", "journalctl"), 0o755)
        return os.path.join(self.home, "bin") + ":/usr/bin:/bin"

    def test_log_search_says_how_far_back_it_looked(self):
        # Only the newest lines are searched: when that is not the whole boot, the answer says from when
        tick = lambda i: "2026-10-30T%02d:%02d:%02d+0100 pc app[1]: tick %d" % (10 + i // 3600, i // 60 % 60, i % 60, i)
        path = self.fake_journal(["2026-10-30T09:59:59+0100 pc kernel: Linux version 7.2"]
                                 + [tick(i) for i in range(30000)])
        out = self.tool("read_log", {"search": "Linux version"}, PATH=path)
        self.assertIn("Linux version 7.2", out)
        path = self.fake_journal(["2026-10-30T09:59:59+0100 pc kernel: Linux version 7.2"]
                                 + [tick(i) for i in range(200000)])  # more than read_log searches
        out = self.tool("read_log", {"search": "Linux version"}, PATH=path)
        self.assertNotIn("since boot", out)
        self.assertIn("since 2026-10-30T", out)
        # journalctl -n counts messages: two messages of many lines are the whole boot
        path = self.fake_journal(["2026-10-30T09:59:59+0100 pc kernel: Linux version 7.2",
                                  "2026-10-30T10:00:00+0100 pc app[1]: dump"] + ["    line %d" % i for i in range(200000)])
        out = self.tool("read_log", {"search": "Linux version"}, PATH=path)
        self.assertIn("since boot", out)

    def test_log_search_is_text_not_a_pattern(self):
        # The model's search is text (| between choices), never run as a pattern: (a|a)*b took minutes
        path = self.fake_journal(["2026-10-30T10:00:%02d+0100 pc app[1]: " % (i % 60) + "a" * 60 for i in range(3000)]
                                 + ["2026-10-30T10:01:00+0100 pc app[1]: a.b error here"])
        started = time.time()
        out = self.tool("read_log", {"search": "(a|a)*b"}, PATH=path)
        self.assertLess(time.time() - started, 10)
        self.assertIn("No lines", out)
        self.assertIn("a.b error", self.tool("read_log", {"search": "a.b"}, PATH=path))
        self.assertIn("a.b error", self.tool("read_log", {"search": "nothing|ERROR"}, PATH=path))

    def test_log_keeps_messages_whole(self):
        # A message over more lines: shown whole or not at all, and hidden as a whole (YAML, a key's lines)
        head = "2026-10-30T10:00:00+0100 pc app[1]: "
        pad = " " * len(head)
        lines = [head + "config:", pad + "  password:", pad + "    blockpw1", pad + "  user: bob",
                 head + "-----BEGIN OPENSSH PRIVATE KEY-----", pad + "b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQ/x+",
                 pad + "-----END OPENSSH PRIVATE KEY-----"]
        many = [head + "msg %d" % i + "".join("\n" + pad + "more %d" % j for j in range(9)) for i in range(20)]
        path = self.fake_journal(lines + many)
        out = self.tool("read_log", {}, PATH=path)
        body = out.split("\n")[1:]
        self.assertFalse(body[0][:1].isspace(), body[0])  # not the middle of a message
        out = self.tool("read_log", {"search": "config|BEGIN"}, PATH=path)
        self.assertIn("user: bob", out)
        self.assertNotIn("blockpw1", out)
        self.assertNotIn("b3BlbnNzaC1rZXk", out)

    def test_log_messages_are_masked_as_messages(self):
        # A message is not a setting's own line (token=abc rejected... hid all after it), and a program with a
        # space in its name (Firefox's "Web Content") keeps its YAML's indentation, so its password: hides the next
        head = "2026-10-30T10:00:00+0100 pc app[1]: "
        web = "2026-10-30T10:00:01+0100 pc Web Content[123]: "
        pad = " " * len(web)
        path = self.fake_journal([head + "token=abc rejected for user bob", head + "Credentials: none provided by client",
                                  head + "TOKEN EXPIRED after 30 minutes", web + "config:", pad + "  password:",
                                  pad + "    webpw1", pad + "  user: bob"])
        out = self.tool("read_log", {}, PATH=path)
        for shown in ("token=[hidden] rejected for user bob", "provided by client", "TOKEN EXPIRED after 30 minutes",
                      pad + "  user: bob"):
            self.assertIn(shown, out)
        self.assertNotIn("abc", out)
        self.assertNotIn("webpw1", out)

    def test_auth_scheme_in_a_log_message_takes_its_credential(self):
        # A message's value is one word, but after an auth scheme (Basic, Bearer, Token, Negotiate) the word is the
        # scheme, and the credential after it was shown: AUTH_HEADER=[hidden] dXNlcjpwYXNz
        head = "2026-11-06T10:00:00+0100 pc app[1]: "
        path = self.fake_journal([head + "AUTH_HEADER=Basic dXNlcjpwYXNzd29yZA== sent", head + "TOKEN=bearer abcdefgh1",
                                  head + "api_token: Token tok12345 for bob", head + "auth=Negotiate YIIneg0123 done",
                                  head + "token=abc rejected for user bob"])
        out = self.tool("read_log", {}, PATH=path)
        for secret in ("dXNlcjpwYXNz", "abcdefgh1", "tok12345", "YIIneg0123", "abc "):
            self.assertNotIn(secret, out)
        for shown in ("[hidden] sent", "[hidden] for bob", "[hidden] done", "token=[hidden] rejected for user bob"):
            self.assertIn(shown, out)

    def test_deep_arguments_give_an_error_not_a_traceback(self):
        # JSON nested deeper than Python recurses (unfit_text, json.loads) gave a RecursionError traceback
        for depth in (1500, 20000):  # (one argument is at most 128 KiB)
            # a list in lists, and an object in objects' values (unfit_text looks into both)
            for args in ("[" * depth + "]" * depth, '{"a":' * depth + '"x"' + "}" * depth):
                out = subprocess.run([os.path.join(ROOT, "tools", "bin", "add_todo"), args],
                                     env={"HOME": self.home, "PATH": "/usr/bin:/bin", "MASCOT_TOOLS_ALLOWED": "add_todo",
                                          "MASCOT_TODO_FILE": os.path.join(self.home, "todo.md")},
                                     capture_output=True, text=True, timeout=30)
                self.assertNotIn("Traceback", out.stdout + out.stderr, (depth, args[:2]))
                self.assertIn("error:", out.stdout, (depth, args[:2]))

    def test_more_shell_histories_are_private(self):
        # Even with all of home's dotfiles allowed: zsh's other names and XDG places, fish's, and other programs'
        histories = [".zhistory", ".zsh_history", ".bash_history", ".python_history", ".psql_history", ".mysql_history",
                     ".sqlite_history", ".lesshst", ".node_repl_history", ".local/state/zsh/history",
                     ".local/state/bash/history", ".config/fish/fish_history", ".local/share/fish/fish_history",
                     ".local/state/lesshst", ".local/state/nvim/shada/main.shada", ".config/zsh/.zsh_history"]
        allowed = ";".join(["~/.local", "~/.config"] + ["~/" + h for h in histories if "/" not in h])
        for rel in histories:
            self.write(rel, "mysql -phunter2\n")
            out = self.tool("read_file", {"path": "~/" + rel}, allowed)
            self.assertIn("private", out, rel)
            self.assertNotIn("hunter2", out, rel)
        out = self.tool("search_file", {"path": "~/.config", "text": "mysql"}, allowed)
        self.assertNotIn("hunter2", out)

    def test_a_pipe_is_not_waited_for(self):
        # A FIFO (mkfifo) blocks open() until someone writes: read_file, search_file and look_at_image waited forever
        os.mkfifo(os.path.join(self.home, "pipe"))
        os.mkfifo(os.path.join(self.home, "pipe.png"))
        self.write("docs/notes.txt", "pipe dreams\n")
        os.mkfifo(os.path.join(self.home, "docs", "pipe.txt"))
        base = self.fake_ollama({"gemma4:12b": {"response": "a cat"}})
        self.aichat_config(base + "/v1")
        image = {"MASCOT_VISION_MODEL": "gemma4:12b", "AICHAT_CONFIG_DIR": os.path.join(self.home, "aichat")}
        for tool, args, env in (("read_file", {"path": "~/pipe"}, {}), ("search_file", {"path": "~/pipe", "text": "x"}, {}),
                                ("look_at_image", {"path": "~/pipe.png"}, image)):
            started = time.monotonic()
            out = self.tool(tool, args, **env)
            self.assertLess(time.monotonic() - started, 5, tool)
            self.assertIn("not a file", out, tool)
        out = self.tool("search_file", {"path": "~/docs", "text": "pipe"})
        self.assertIn("pipe dreams", out)

    def test_odd_characters_give_an_error_not_a_traceback(self):
        # JSON can carry a NUL or a lone surrogate, which no file name or text file can hold
        todo = os.path.join(self.home, "lists", "todo.md")
        reminders = os.path.join(self.home, "lists", "reminders.md")
        lists = {"MASCOT_TODO_FILE": todo, "MASCOT_REMINDER_FILE": reminders}
        self.tool("add_todo", {"item": "milk"}, **lists)
        self.tool("set_reminder", {"when": "1h", "text": "tea"}, **lists)
        for odd in ("a\0b", "a\ud800b"):
            for tool, args in (("read_file", {"path": odd}), ("list_directory", {"path": odd}),
                               ("search_file", {"path": odd, "text": "x"}), ("search_file", {"path": "~", "text": odd}),
                               ("look_at_image", {"path": odd}), ("add_todo", {"item": odd}),
                               ("remove_todo", {"item": odd}), ("edit_todo", {"item": "1", "text": odd}),
                               ("cancel_reminder", {"item": odd}), ("set_reminder", {"when": "1h", "text": odd})):
                out = self.tool(tool, args, MASCOT_VISION_MODEL="", **lists)
                self.assertNotIn("Traceback", out, (tool, odd))
                self.assertIn("error:", out, (tool, odd))
        self.assertEqual(sorted(os.listdir(os.path.dirname(todo))), ["reminders.md", "todo.md"])
        with open(todo) as f:
            self.assertIn("milk", f.read())
        # And a change that cannot be written leaves no empty <file>.<pid>.tmp behind
        tools = tools_module()
        with self.assertRaises(UnicodeError):
            tools.locked_change(todo, lambda lines: lines.append("- [ ] a\ud800b"))
        self.assertEqual(sorted(os.listdir(os.path.dirname(todo))), ["reminders.md", "todo.md"])

    def test_more_places_with_tokens_are_private(self):
        for rel in (".config/containers/auth.json", ".config/github-copilot/hosts.json", ".config/hub",
                    ".config/gcloud/application_default_credentials.json", ".config/sops/age/keys.txt",
                    ".config/fish/fish_variables", ".config/Code/User/globalStorage/state.vscdb",
                    ".config/doctl/config.yaml", ".terraform.d/credentials.tfrc.json", "docs/auth.json"):
            self.write(rel, f"{{\"token\": \"{KEY}\"}}\n")
            # Even when CHAT_DOTFILES lets the mascot see all of ~/.config and ~/.terraform.d
            out = self.tool("read_file", {"path": "~/" + rel}, "~/.config;~/.terraform.d")
            self.assertIn("private", out, rel)
            self.assertNotIn(KEY[:12], out, rel)

    def test_hard_link_to_a_secret_refused(self):
        # A hard link is the file itself, not a link check_path can follow: one with more names is not read
        secret = self.write(".ssh/id_ed25519", "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXk\n")
        os.makedirs(os.path.join(self.home, "docs"))
        os.link(secret, os.path.join(self.home, "docs", "hard"))
        self.write("docs/notes.txt", "OPENSSH notes\n")
        out = self.tool("read_file", {"path": "~/docs/hard"})
        self.assertIn("hard link", out)
        self.assertNotIn("b3BlbnNzaC1rZXk", out)
        out = self.tool("search_file", {"path": "~/docs", "text": "OPENSSH"})
        self.assertIn("notes.txt", out)
        self.assertNotIn("b3BlbnNzaC1rZXk", out)
        self.assertNotIn("PRIVATE KEY", out)

    def test_plain_file_unchanged(self):
        self.write("notes.txt", "buy milk\nthe meeting is at 10\n")
        self.assertIn("buy milk\nthe meeting is at 10", self.tool("read_file", {"path": "~/notes.txt"}))


if __name__ == "__main__":
    unittest.main()
