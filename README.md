# Landware plugin

New Zealand property, council and GIS data, with skills that write site assessments.

## Install

```bash
claude plugin marketplace add zeme-dev/landware-plugin
claude plugin install landware@landware
```

## Claude app

Add the plugin from the Claude directory once listed.

## OpenAI

Choose [connector.png](shared/connector.png) when adding the MCP server. Dot uses this icon.

## Sign in

Claude asks you to sign in with Landware the first time a tool runs.

## Build and check

```bash
python3 scripts/build.py  # dist/claude.zip, dist/openai.zip
python3 scripts/build.py --check
python3 scripts/check.py
```

## Privacy

https://www.landware.co.nz/privacy.html

## Licence

MIT
