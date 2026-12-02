/**
 * Node tests for lemonade stand game logic.
 * Run: node games/lemonade-stand/game-logic.test.js
 */
"use strict";

var L = require("./game-logic.js");
var passed = 0;
var failed = 0;

function assert(cond, msg) {
  if (cond) {
    passed += 1;
    console.log("  PASS  " + msg);
  } else {
    failed += 1;
    console.log("  FAIL  " + msg);
  }
}

function assertEq(a, b, msg) {
  var ok = a === b;
  if (!ok && typeof a === "number" && typeof b === "number") {
    ok = Math.abs(a - b) < 1e-9;
  }
  assert(ok, msg + " (got " + JSON.stringify(a) + ", expected " + JSON.stringify(b) + ")");
}

console.log("\nLemonade Stand game-logic tests\n");

// --- Integer cents math ---
console.log("cents math");
(function () {
  assertEq(L.toCents(20), 2000, "toCents(20) → 2000");
  assertEq(L.toCents(0.5), 50, "toCents(0.5) → 50");
  assertEq(L.toCents(1.01), 101, "toCents(1.01) → 101");
  assertEq(L.toCents(19.99), 1999, "toCents(19.99) → 1999");
  assertEq(L.fromCents(1995), 19.95, "fromCents(1995) → 19.95");
  assertEq(L.formatMoney(1995), "$19.95", "formatMoney positive");
  assertEq(L.formatMoney(-1995), "-$19.95", "formatMoney negative uses ASCII hyphen");
  assertEq(L.formatMoney(0), "$0.00", "formatMoney zero");
  assertEq(L.formatMoney(5), "$0.05", "formatMoney pads cents");
  assertEq(L.COSTS.lemon, 50, "lemon cost is 50 cents");
  assertEq(L.STARTING_CASH, 2000, "starting cash is 2000 cents");
  assertEq(typeof L.STARTING_CASH, "number", "starting cash is a number");
  assert(Number.isInteger(L.STARTING_CASH), "starting cash is an integer");

  var plan = L.purchaseCost({ lemons: 2, sugar: 2, cups: 2 });
  assertEq(plan.cost, 2 * 50 + 2 * 25 + 2 * 10, "purchaseCost is integer cents");
  assert(Number.isInteger(plan.cost), "purchase cost integer");

  var afford = L.affordPurchase(2000, { lemons: 100, sugar: 100, cups: 100 });
  assert(Number.isInteger(afford.cashAfter), "cashAfter is integer cents");
  assert(afford.cashAfter >= 0, "capped buy cashAfter ≥ 0");
  assertEq(
    afford.cashAfter,
    2000 - afford.purchase.cost,
    "cashAfter = start − cost (cents)"
  );
})();

// --- Score: profit + sales, day-normalized, zero-sales near zero ---
console.log("\nscore");
(function () {
  assertEq(
    L.computeScore({ netProfitCents: 0, totalSold: 0, days: 7 }),
    0,
    "zero sales + zero profit → score 0"
  );
  assertEq(
    L.computeScore({ netProfitCents: 0, totalSold: 0, days: 14 }),
    0,
    "zero sales on 14-day run → score 0"
  );

  // Holding starting cash with no sales (play empty days)
  var idle = L.createGame({ seed: 11, days: 7 });
  while (!idle.getState().finished) idle.runDay(1);
  var idleSummary = idle.summarize();
  assertEq(idleSummary.totalSold, 0, "idle run sold nothing");
  assertEq(idleSummary.netProfitCents, 0, "idle run profit 0 (still holding $20)");
  assertEq(idleSummary.score, 0, "idle hold-cash run scores 0 (not cash×10)");

  // Same per-day averages → same score across day lengths
  var s7 = L.computeScore({ netProfitCents: 700, totalSold: 70, days: 7 });
  var s14 = L.computeScore({ netProfitCents: 1400, totalSold: 140, days: 14 });
  assertEq(s7, s14, "7-day and 14-day with same per-day averages match");

  var s10 = L.computeScore({ netProfitCents: 1000, totalSold: 100, days: 10 });
  assertEq(s7, s10, "10-day with same per-day averages matches 7-day");

  // Profit and cups both contribute; holding cash alone does not
  var profitOnly = L.computeScore({ netProfitCents: 700, totalSold: 0, days: 7 });
  var soldOnly = L.computeScore({ netProfitCents: 0, totalSold: 70, days: 7 });
  var both = L.computeScore({ netProfitCents: 700, totalSold: 70, days: 7 });
  assert(profitOnly > 0, "profit alone scores > 0");
  assert(soldOnly > 0, "sales alone score > 0");
  assertEq(both, profitOnly + soldOnly, "score = profit term + sales term");
  assert(
    both > L.computeScore({ netProfitCents: 0, totalSold: 0, days: 7 }),
    "activity beats idle"
  );

  // Selling run scores above idle hold-cash
  var seller = L.createGame({ seed: 77, days: 7 });
  seller.buy({ lemons: 40, sugar: 40, cups: 40 });
  while (!seller.getState().finished) {
    seller.buy({ lemons: 5, sugar: 5, cups: 5 });
    seller.runDay(1);
  }
  var soldSummary = seller.summarize();
  assert(soldSummary.totalSold > 0, "seller sold some cups");
  assert(soldSummary.score > idleSummary.score, "selling scores above idle cash-hold");

  // Losing runs floor at 0 (never negative)
  assertEq(
    L.computeScore({ netProfitCents: -1995, totalSold: 0, days: 7 }),
    0,
    "pure loss formula floors at 0"
  );
  assertEq(
    L.computeScore({ netProfitCents: -50000, totalSold: 3, days: 14 }),
    0,
    "huge loss with a few sales still floors at 0"
  );
  var loser = L.createGame({ seed: 5, days: 10 });
  while (!loser.getState().finished) {
    loser.buy({ lemons: 1000, sugar: 1000, cups: 1000 });
    loser.runDay(0.25);
  }
  var loserSummary = loser.summarize();
  assert(loserSummary.netProfitCents < 0, "deliberate-loss run lost money (net " + loserSummary.netProfitCents + ")");
  assertEq(loserSummary.score, 0, "losing run scores 0");
  assert(loserSummary.score >= 0, "losing run score is not negative");
  var minScore = Infinity;
  [7, 10, 14].forEach(function (d) {
    [1, 2, 3, 5, 42, 99].forEach(function (seed) {
      [0.25, 1, 5].forEach(function (price) {
        var g = L.createGame({ seed: seed, days: d });
        while (!g.getState().finished) {
          g.buy({ lemons: 50, sugar: 50, cups: 50 });
          g.runDay(price);
        }
        minScore = Math.min(minScore, g.summarize().score);
      });
    });
  });
  assert(minScore >= 0, "score >= 0 across 54 seeded games (min " + minScore + ")");
})();

// --- Seeded RNG / forecast reproducibility ---
console.log("\nseeded runs");
(function () {
  var g1 = L.createGame({ seed: 42, days: 7 });
  var g2 = L.createGame({ seed: 42, days: 7 });
  assertEq(g1.getState().days, 7, "days set to 7");
  var cards1 = [];
  var cards2 = [];
  for (var d = 0; d < 7; d++) {
    cards1.push({
      w: g1.getState().today.weather.id,
      e: g1.getState().today.event.id,
    });
    cards2.push({
      w: g2.getState().today.weather.id,
      e: g2.getState().today.event.id,
    });
    g1.runDay(1);
    g2.runDay(1);
  }
  assert(
    JSON.stringify(cards1) === JSON.stringify(cards2),
    "same seed → identical weather/event sequence"
  );

  var g3 = L.createGame({ seed: 99, days: 7 });
  var cards3 = [];
  for (var j = 0; j < 7; j++) {
    cards3.push({
      w: g3.getState().today.weather.id,
      e: g3.getState().today.event.id,
    });
    g3.runDay(1);
  }
  assert(
    JSON.stringify(cards1) !== JSON.stringify(cards3),
    "different seed → different weather/event sequence"
  );
})();

// --- No negative cash ---
console.log("\nno negative cash");
(function () {
  var g = L.createGame({ seed: 7, days: 7 });
  var result = g.buy({ lemons: 1000, sugar: 1000, cups: 1000 });
  assert(result.ok, "buy returns ok when capped");
  assert(result.capped, "huge order is capped");
  assert(g.getState().cashCents >= 0, "cash never negative after capped buy");
  assertEq(g.getState().cashCents, result.cashCents, "reported cash matches state");

  var afford = L.affordPurchase(500, { lemons: 20, sugar: 20, cups: 20 });
  assert(afford.cashAfter >= 0, "affordPurchase cashAfter ≥ 0");
  assert(afford.purchase.cost <= 500, "capped cost ≤ available cash");
  assertEq(
    afford.purchase.cost,
    afford.purchase.lemons * L.COSTS.lemon +
      afford.purchase.sugar * L.COSTS.sugar +
      afford.purchase.cups * L.COSTS.cup,
    "capped line items match cost"
  );

  var g2 = L.createGame({ seed: 3, days: 7 });
  g2.buy({ lemons: 30, sugar: 30, cups: 30 });
  var cashBefore = g2.getState().cashCents;
  var r2 = g2.buy({ lemons: 50, sugar: 0, cups: 0 });
  assert(g2.getState().cashCents >= 0, "second buy still non-negative");
  if (cashBefore < L.COSTS.lemon) {
    assertEq(r2.purchase.lemons, 0, "cannot buy a lemon with insufficient cash");
    assertEq(g2.getState().cashCents, cashBefore, "cash unchanged when nothing affordable");
  }
})();

// --- Price extremes ---
console.log("\nprice extremes");
(function () {
  var weather = L.WEATHER[0];
  var event = L.EVENTS[0];
  var low = L.demandCustomers(25, weather, event, L.createRng(55));
  var mid = L.demandCustomers(100, weather, event, L.createRng(55));
  var high = L.demandCustomers(500, weather, event, L.createRng(55));
  assert(high < mid, "max price draws fewer customers than ideal price");
  assert(high <= 2, "extreme high price → near-zero demand (got " + high + ")");
  assert(low >= mid, "bargain price draws at least as many as ideal");

  function playPrice(priceDollars) {
    var g = L.createGame({ seed: 77, days: 7 });
    g.buy({ lemons: 40, sugar: 40, cups: 40 });
    return g.runDay(priceDollars).day;
  }
  var cheapDay = playPrice(0.25);
  var priceyDay = playPrice(5.0);
  assert(priceyDay.sold < cheapDay.sold, "sold cups: high price < low price (same seed/stock)");
  assert(priceyDay.customersWanted < cheapDay.customersWanted, "wanted customers fall at $5");
  assertEq(L.clampPrice(99), 500, "price clamps to max 500 cents");
  assertEq(L.clampPrice(0), 25, "price clamps to min 25 cents");
  assertEq(L.clampPriceCents(9999), 500, "clampPriceCents caps at 500");
})();

// --- Day bounds & ledger ---
console.log("\nday bounds and ledger");
(function () {
  assertEq(L.clampDays(3), 7, "days floor at 7");
  assertEq(L.clampDays(30), 14, "days cap at 14");
  assertEq(L.clampDays(10), 10, "days 10 allowed");

  var g = L.createGame({ seed: 1, days: 7 });
  assertEq(g.getState().cashCents, L.STARTING_CASH, "starts at 2000 cents");
  g.buy({ lemons: 4, sugar: 4, cups: 4 });
  var afterBuy = g.getState().cashCents;
  var day = g.runDay(1).day;
  assertEq(day.balanceCents, g.getState().cashCents, "day balance matches state cash");
  assertEq(day.balanceCents, afterBuy + day.revenueCents, "cash = prior + revenue (cents)");
  assertEq(day.revenueCents, day.sold * day.priceCents, "revenue = sold × price cents");
  assert(Number.isInteger(day.revenueCents), "revenue is integer cents");
  assert(Number.isInteger(day.profitCents), "profit is integer cents");
  assert(day.lesson && day.lesson.length > 10, "daily money lesson present");

  while (!g.getState().finished) {
    g.buy({ lemons: 2, sugar: 2, cups: 2 });
    g.runDay(1);
  }
  var summary = g.summarize();
  assert(typeof summary.score === "number", "end score is a number");
  assert(typeof summary.takeaway === "string" && summary.takeaway.length > 10, "end takeaway present");
  assertEq(summary.days, 7, "summary days = 7");
})();

console.log("\n----");
console.log("Passed: " + passed + "  Failed: " + failed);
console.log("----\n");
process.exit(failed ? 1 : 0);
