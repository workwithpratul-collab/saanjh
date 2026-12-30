# Saanjh

A concept website for a wedding resort near Raipur, in Hindi and English. The resort is not real. The prices, sizes and names are samples.

Live: https://workwithpratul-collab.github.io/saanjh/

You open a wedding card and stand at the gate of a lawn at dusk. Light the lamps, choose a function, choose how many are coming, and the lawn changes. Then try what happens when the light goes, when it rains, when 200 more come, or when it is past ten.

## Run it

1. Open this folder in VS Code.
2. Open the terminal inside VS Code and run `npm install`, then `npm run dev`.
3. Open the address it prints.

| Command | What it does |
|---|---|
| `npm run check` | Lint, types, unit tests, build, project checks, security |
| `npm run test:browser` | Walks the whole site on a phone and a desktop |

Pushing to `main` runs every check and then publishes.

## Where things are

| Folder | What is in it |
|---|---|
| `pages/` | The page templates. Built pages for both languages come from here |
| `src/data/words.json` | Every word, in both languages |
| `src/data/resort.js` | Guests, seats, rooms, rates |
| `src/world/` | The lawn: loading light layers and mixing them |
| `src/evening.js` | The first page: lamps, functions, what if, the card |
| `src/page.js` | The other pages, and the resort's ledger |
| `public/lawn/` | The light layers of every scene |
| `tools/lawn/` | The Blender scripts that made the scenes |

Read [DECISIONS.md](DECISIONS.md) for why it is built this way, [docs/DESIGN.md](docs/DESIGN.md) for the look, and [docs/HANDOVER.md](docs/HANDOVER.md) before giving it to a real resort.
