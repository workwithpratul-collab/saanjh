# Before a real resort uses this

1. Photograph the real lawn from the gate, or have it modelled. The pictures here are of a place that does not exist.
2. Replace every number in `src/data/resort.js`: seats, rooms, rates, plate prices, sizes.
3. Check every promise in `src/data/words.json` with the owner: generator, rain hall, caterer, refund, parking, timings, liquor licence.
4. Put the real phone and WhatsApp number in `src/config.js`, then set `IS_DEMO` to `false`.
5. Send enquiries somewhere real. Today `src/data/ledger.js` keeps them in the visitor's own browser. It needs a small server, a sign-in for the office, a privacy note and spam protection.
6. Give the ledger real booked dates before saying any date is free. The site never says so today.
7. Remove the sample families, the concept labels and `noindex`.
8. Have a native reader check the Hindi, and run `python3 tools/fonts.py` after changing it.
