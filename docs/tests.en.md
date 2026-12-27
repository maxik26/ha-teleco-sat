# What has been tested

*[Deutsche Version](tests.md) · [Back to the instructions](../README.en.md)*

## With a real antenna

| Function | Status |
|---|---|
| Status, voltage, satellite list | tested on a real antenna |
| Deploy with satellite search, retract | tested on a real antenna |
| Pairing during setup | only tested against a simulation |
| Choosing another satellite | only tested against a simulation |
| Moving the dish by hand | not included |
| Bluetooth proxies | not tested |

Tested with one TeleSat BT and Home Assistant 2026.12 on a Raspberry Pi 5.

If you try it with your antenna, please [open an issue](https://github.com/maxik26/ha-teleco-sat/issues) and tell us which model you have and what worked.

## What the integration sends

- A movement command is sent only when you press a button, or when you choose a satellite while the dish is up, and then exactly once.
- Everything else is a read-only query.
- The integration never sends firmware commands.

## Automated tests

On every change, GitHub runs the tests and the official Home Assistant check (hassfest). The tests use a simulated antenna, so nothing moves.

To run them yourself with Python 3.14:

```
pip install -r requirements_test.txt
pytest
```
