<img src="site/icono.svg" width="88" alt="OpenStudio logo: four keys, orange, turquoise, yellow and blue">

# OpenStudio

[Español](README.md) · [Website](https://openstudio.fronios.dev) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

An open source recording studio (DAW) that you can change to fit the way you work. It records, edits, mixes and masters, and it is written in [Blood](https://github.com/anomalyco/blood).

![Main window](docs/img/ventana.png)

> [!WARNING]
> This is a **prototype**. It runs on Apple Silicon Macs and has only been tested with virtual audio devices, not a physical interface. Windows and Linux are goals, but their audio layers don't exist yet. There is no installer: you build it yourself. The interface is in Spanish for now.

## What works today

- Multitrack recording with count-in, cycle, punch, takes and comping. Takes survive a crash.
- Non-destructive editing, crossfades, automation and undo.
- 37 built-in effects, including Carrete, a 3D tape machine, a 3D rack of eleven studio machines, and two 3D drum machines with a step sequencer (Tamborazo 16 and Voltaje 16), plus LUFS metering and a mastering assistant.
- Audio Units from other makers, each in its own process.
- Mixing and headphone mixes from a phone's browser.
- A command line tool and an MCP server. An assistant can hear the mix in numbers without exporting it. Its changes wait for approval, unless a person turns on AI control in the window, which starts off in every session.

## Build it

You need macOS 15 or later on Apple Silicon and the Xcode Command Line Tools.

```bash
curl -fsSL https://blood-lang.org/install.sh | sh
```

```bash
export PATH="$HOME/.blood/bin:$PATH"
```

```bash
blood build bdaw_app.main -o build/openstudio && blood build bdaw_app.ctl.main -o build/openstudioctl && python3 tools/make_app.py && open build/OpenStudio.app
```

Run the tests with `blood test`. The internal packages keep the short name `bdaw`, from the project's first name, Blood DAW.

## Contribute

Everyone is welcome, in Spanish or English. Every change goes through a pull request, with tests and a review before it is merged. See [CONTRIBUTING.md](CONTRIBUTING.md).
