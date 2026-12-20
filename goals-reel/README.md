# Top 4 Goals of the Week (procedural reel)

`top4_goals_reel.mp4` — 1080×1920, 30 fps, 26.5 s, with soundtrack.

Everything is generated in code: the stadium, players, ball, graphics, music, crowd and sound effects.
The league, clubs and players are fictional.

Re-render:

```bash
node render.mjs info info.json            # timeline + sound events
node render.mjs video video.mp4           # frames from scene.js (headless Chromium)
python3 audio.py info.json audio.wav      # soundtrack (numpy + scipy)
ffmpeg -i video.mp4 -i audio.wav -c:v copy -c:a aac -b:a 192k -shortest top4_goals_reel.mp4
```

Edit names, teams, scores and goal choreography in the clip definitions (`C1`–`C4`) in `scene.js`.
