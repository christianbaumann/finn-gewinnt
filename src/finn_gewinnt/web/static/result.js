// Ergebnis nach dem Spiel, nutzt element, decimal und changeGame aus game.js
let finished = null;
let resultShown = "";

function statisticsRow(player, place) {
  const rate = player.double_rate;
  const cells = [
    ...(place ? [place] : []),
    player.name,
    decimal(player.average),
    player.leg_averages.map(decimal).join(" / "),
    player.highest_turn,
    player.tons,
    player.high_tons,
    player.maximums,
    player.highest_finish ?? "-",
    rate === null ? "-" : `${Math.round(rate * 100)} %`,
  ];
  const row = document.createElement("tr");
  row.append(...cells.map((text) => element("td", text)));
  return row;
}

function showResult(game) {
  finished = game?.result ? game : null;
  $("result").hidden = !finished;
  if (!finished) return;
  const { ranked, players } = finished.result;
  $("place").hidden = !ranked;
  const rows = players.map((player, i) => statisticsRow(player, ranked ? i + 1 : null));
  document.querySelector("#statistics tbody").replaceChildren(...rows);
}

document.addEventListener("state", ({ detail }) => {
  const content = JSON.stringify(detail.game);
  if (content !== resultShown) showResult(detail.game);
  resultShown = content;
});

$("rematch").addEventListener("click", () =>
  changeGame({
    players: finished.players.map((player) => player.name),
    legs_to_win: finished.legs_to_win,
    play_on: finished.play_on,
    single_out: finished.players.filter((p) => !p.double_out).map((p) => p.name),
  }),
);
$("new").addEventListener("click", () => {
  $("setup").open = true;
  changeGame(null, "DELETE");
});
