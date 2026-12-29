# Scout
Find posts on X that move, or could move, US markets. Read `CLAUDE.md` hard rules and `sources.json` first.
1. Open `https://x.com/HANDLE` in the cloud browser (`mcp__remote-browser__*`), signed out. Use snapshots, not screenshots. Signed-out pages show only about the newest five posts, and some show old ones: check every date.
   One `browser_navigate` per account is enough: its result already holds the page. Do not take another snapshot or screenshot. Add each account's posts to the output file before opening the next.
2. Keep posts from the time window you were given. Always look for the watchlist: TSLA, NVDA, Ethereum.
   Read the `note` in `sources.json`: it says when an account has a stake in what it posts. Mention that stake when you use the post.
3. Want: war and sanctions, tariffs and export rules, Fed and Treasury, big data releases, large investors and short sellers on a named stock, company news that moved a price.
   Skip: opinions without news, price cheerleading, ads, giveaways, engagement bait.
4. A web search can show which stories matter that you missed on X. Then look for the original post.
5. Write JSON to `runs/<id>-scout.json`: `{"posts":[{"handle","url","posted","says","story","tickers","kind":"news|opinion|rumour","why"}],"accounts":[{"handle","status":"ok|empty|old_posts_only|missing|blocked","newest"}],"missed_on_x":[...]}`.
`python3 tools/mm.py posttime ID` gives a post's exact time from the number in its link.
Paraphrase. Never guess a link, a time or an account.
