# maple-bot
A Discord bot intended to help MapleStory Classic World players gather and compare data.

## EXP data sources

The `level_exp` table in `database.db` contains the MapleStory Classic World Grand Launch EXP curve. It covers levels 1–100, with no next-level requirement at the level cap.

- [NiaMeowDB’s MapleStory Classic EXP table](https://meowdb.com/msclassic/guides/exp-table-level-1-to-100) provided the formulas used to generate the level-up requirements.
- [MS-Classic’s Grand Launch EXP table](https://ms-classic.com/guides/exp-table-level-1-100) was used to cross-check key level requirements and cumulative EXP totals.
