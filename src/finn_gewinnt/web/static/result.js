// Ergebnis nach dem Spiel, nutzt views und changeGame aus game.js
let finished = null;
let resultShown = "";

function showResult(game) {
  finished = game?.result ? game : null;
  $("result").hidden = !finished;
  if (finished) $("standings").replaceChildren(...views[game.type].showResult(game.result, game));
}

document.addEventListener("state", ({ detail }) => {
  if (detail.game && !views[detail.game.type]) return; // wie in game.js
  const content = JSON.stringify(detail.game);
  if (content !== resultShown) showResult(detail.game);
  resultShown = content;
});

$("rematch").addEventListener("click", () =>
  changeGame({
    type: finished.type,
    players: finished.players.map((player) => player.name),
    legs_to_win: finished.legs_to_win,
    options: views[finished.type].rematch(finished),
  }),
);
$("new").addEventListener("click", () => {
  $("setup").open = true;
  changeGame(null, "DELETE");
});
