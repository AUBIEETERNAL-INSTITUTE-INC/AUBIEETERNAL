/**
 * Lemonade Stand budgeting game — pure logic (browser + Node).
 * Money is integer cents. Offline, no network, no accounts, no tracking.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.LemonadeStand = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  // All money values are integer cents.
  var COSTS = Object.freeze({
    lemon: 50,
    sugar: 25,
    cup: 10,
  });

  var STARTING_CASH = 2000; // $20.00
  var MIN_DAYS = 7;
  var MAX_DAYS = 14;
  var IDEAL_PRICE = 100; // $1.00
  var MIN_PRICE = 25; // $0.25
  var MAX_PRICE = 500; // $5.00
  /** Score: avg daily profit (cents) + 50 × avg daily cups sold, never below 0. */
  var SCORE_CUP_BONUS = 50;

  var WEATHER = Object.freeze([
    { id: "sunny", demandMult: 1.15, label: { en: "Sunny", es: "Soleado" } },
    { id: "hot", demandMult: 1.4, label: { en: "Hot", es: "Caluroso" } },
    { id: "cloudy", demandMult: 0.85, label: { en: "Cloudy", es: "Nublado" } },
    { id: "rainy", demandMult: 0.45, label: { en: "Rainy", es: "Lluvioso" } },
  ]);

  var EVENTS = Object.freeze([
    { id: "none", demandMult: 1.0, label: { en: "Quiet street", es: "Calle tranquila" } },
    { id: "fair", demandMult: 1.5, label: { en: "Street fair nearby", es: "Feria cercana" } },
    { id: "rival", demandMult: 0.65, label: { en: "Rival stand opens", es: "Puesto rival abre" } },
    { id: "school", demandMult: 1.25, label: { en: "School lets out early", es: "Salida temprana de la escuela" } },
    { id: "construction", demandMult: 0.55, label: { en: "Road work blocks traffic", es: "Obras bloquean el tráfico" } },
  ]);

  function toCents(dollars) {
    var n = Number(dollars);
    if (!isFinite(n)) return 0;
    return Math.round(n * 100);
  }

  function fromCents(cents) {
    return (cents | 0) / 100;
  }

  /** Format integer cents as $12.34 or -$19.95 (ASCII hyphen-minus). */
  function formatMoney(cents) {
    var c = cents | 0;
    var neg = c < 0;
    var abs = Math.abs(c);
    var whole = Math.floor(abs / 100);
    var frac = abs % 100;
    var body = "$" + whole + "." + (frac < 10 ? "0" : "") + frac;
    return neg ? "-" + body : body;
  }

  /** Mulberry32 — deterministic for a given seed. */
  function createRng(seed) {
    var t = (seed >>> 0) || 1;
    return function next() {
      t += 0x6d2b79f5;
      var r = Math.imul(t ^ (t >>> 15), 1 | t);
      r ^= r + Math.imul(r ^ (r >>> 7), 61 | r);
      return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
    };
  }

  function pick(rng, list) {
    return list[Math.floor(rng() * list.length) % list.length];
  }

  function clamp(n, lo, hi) {
    return Math.max(lo, Math.min(hi, n));
  }

  function clampDays(n) {
    var d = Math.round(Number(n));
    if (!isFinite(d)) d = MIN_DAYS;
    return clamp(d, MIN_DAYS, MAX_DAYS);
  }

  /** Clamp a price given in cents. */
  function clampPriceCents(cents) {
    var p = Math.round(Number(cents));
    if (!isFinite(p)) p = IDEAL_PRICE;
    return clamp(p, MIN_PRICE, MAX_PRICE);
  }

  /** Accept dollars (UI) or cents-sized ints; prefer dollars when |n| <= MAX_PRICE dollars heuristically via flag. */
  function clampPrice(dollarsOrCents, asCents) {
    if (asCents) return clampPriceCents(dollarsOrCents);
    return clampPriceCents(toCents(dollarsOrCents));
  }

  function inventoryCups(inv) {
    return Math.min(inv.lemons | 0, inv.sugar | 0, inv.cups | 0);
  }

  function purchaseCost(buy) {
    var lemons = Math.max(0, Math.floor(Number(buy.lemons) || 0));
    var sugar = Math.max(0, Math.floor(Number(buy.sugar) || 0));
    var cups = Math.max(0, Math.floor(Number(buy.cups) || 0));
    return {
      lemons: lemons,
      sugar: sugar,
      cups: cups,
      cost: lemons * COSTS.lemon + sugar * COSTS.sugar + cups * COSTS.cup,
    };
  }

  /**
   * Cap a purchase so cash never goes negative (integer cents).
   * Prefers complete cup kits, then leftover singles.
   */
  function affordPurchase(cashCents, buy) {
    var plan = purchaseCost(buy);
    var cashLeft = cashCents | 0;
    if (plan.cost <= cashLeft) {
      return { ok: true, purchase: plan, cashAfter: cashLeft - plan.cost };
    }

    var wantL = plan.lemons;
    var wantS = plan.sugar;
    var wantC = plan.cups;
    var setCost = COSTS.lemon + COSTS.sugar + COSTS.cup;
    var kitsWanted = Math.min(wantL, wantS, wantC);
    var kits = Math.min(kitsWanted, Math.floor(cashLeft / setCost));
    var lemons = kits;
    var sugar = kits;
    var cups = kits;
    cashLeft = cashLeft - kits * setCost;

    function addExtras(extraL, extraS, extraC) {
      while (extraL > 0 && cashLeft >= COSTS.lemon) {
        lemons += 1;
        extraL -= 1;
        cashLeft -= COSTS.lemon;
      }
      while (extraS > 0 && cashLeft >= COSTS.sugar) {
        sugar += 1;
        extraS -= 1;
        cashLeft -= COSTS.sugar;
      }
      while (extraC > 0 && cashLeft >= COSTS.cup) {
        cups += 1;
        extraC -= 1;
        cashLeft -= COSTS.cup;
      }
    }

    addExtras(wantL - kits, wantS - kits, wantC - kits);

    if (kitsWanted === 0) {
      lemons = sugar = cups = 0;
      cashLeft = cashCents | 0;
      addExtras(wantL, wantS, wantC);
    }

    var capped = purchaseCost({ lemons: lemons, sugar: sugar, cups: cups });
    var startCash = cashCents | 0;
    return {
      ok: capped.cost <= startCash,
      purchase: capped,
      cashAfter: startCash - capped.cost,
      capped: true,
    };
  }

  function demandCustomers(priceCents, weather, event, rng) {
    var p = clampPriceCents(priceCents);
    var base = 18 + Math.floor(rng() * 10);
    var priceRatio = p / IDEAL_PRICE;
    var priceFactor;
    if (priceRatio <= 1) {
      priceFactor = 1.15 - 0.15 * priceRatio;
    } else {
      priceFactor = Math.pow(1 / priceRatio, 2.2);
    }
    var raw =
      base *
      (weather.demandMult || 1) *
      (event.demandMult || 1) *
      priceFactor;
    return Math.max(0, Math.floor(raw));
  }

  function moneyLesson(dayResult, lang) {
    var es = lang === "es";
    if (dayResult.customersWanted === 0 && dayResult.priceCents >= 300) {
      return es
        ? "Un precio tan alto que nadie compra da cero: el precio es una señal."
        : "A price so high that nobody buys earns zero — price is a signal.";
    }
    if (dayResult.sold === 0 && dayResult.makeable === 0) {
      return es
        ? "Sin inventario no hay ventas. El efectivo quieto no se vuelve limonada."
        : "No stock means no sales. Cash sitting still cannot become lemonade.";
    }
    if (dayResult.customersWanted > dayResult.makeable && dayResult.makeable > 0) {
      return es
        ? "La demanda superó la oferta. El efectivo de ayer pudo comprar más stock hoy."
        : "Demand beat supply. Leftover cash yesterday could have bought more stock today.";
    }
    if (dayResult.makeable > dayResult.sold && dayResult.sold > 0) {
      return es
        ? "Sobró limón: mejor casar el stock con el día y guardar liquidez."
        : "Extra lemons spoiled the chance to keep cash liquid. Match stock to the day.";
    }
    if (dayResult.weather.id === "rainy" && dayResult.sold < 5) {
      return es
        ? "La lluvia reduce el tráfico. Ahorrar un poco amortigua los días lentos."
        : "Rainy days shrink foot traffic. Saving a little cash cushions slow weather.";
    }
    if (dayResult.profitCents > 0) {
      return es
        ? "Ingresos menos costos es ganancia. La ganancia de hoy es el poder de compra de mañana."
        : "Revenue minus costs is profit. Today's profit is tomorrow's buying power.";
    }
    if (dayResult.profitCents < 0) {
      return es
        ? "Gastar más de lo que entra achica el saldo. Los costos van antes que las ventas soñadas."
        : "Spending more than you take in shrinks the balance. Costs come before wishful sales.";
    }
    return es
      ? "Mira el saldo cada día: el efectivo lleva la cuenta de cada decisión."
      : "Track the balance each day — cash is the scoreboard for every choice.";
  }

  function endTakeaway(summary, lang) {
    var es = lang === "es";
    var profit = summary.netProfitCents;
    if (summary.endingCashCents <= 0) {
      return es
        ? "El puesto se quedó sin efectivo. Presupuesta las compras antes de soñar en grande."
        : "The stand ran out of cash. Budget the buys before the big dreams.";
    }
    if (summary.totalSold === 0) {
      return es
        ? "Cero ventas. El efectivo guardado no suma puntos: hay que vender."
        : "Zero sales. Holding cash does not score — you have to sell.";
    }
    if (profit <= 0) {
      return es
        ? "Terminaste en o por debajo del inicio. Baja costos o replantea el precio."
        : "You finished at or below the start. Lower costs or rethink the price next run.";
    }
    if (summary.stockouts > summary.days / 2) {
      return es
        ? "La gente se fue con sed a menudo. Guarda efectivo y reabastece cuando sube la demanda."
        : "Crowds left thirsty often. Hold a little cash and restock when demand spikes.";
    }
    if (summary.unsoldWaste > summary.totalSold) {
      return es
        ? "Compraste más de lo que la calle quería. Compras chicas enseñan más rápido."
        : "You bought more than the street wanted. Smaller buys learn faster than giant ones.";
    }
    if (profit >= summary.startingCashCents) {
      return es
        ? "Hiciste crecer el capital. Precio, stock y clima se acumularon día a día."
        : "You grew the bankroll. Price, stock, and weather sense compounded day by day.";
    }
    return es
      ? "Terminaste adelante. Las ganancias diarias pequeñas se apilan si miras el saldo."
      : "You ended ahead. Small daily profits stack when you watch the balance.";
  }

  /**
   * Score rewards profit over the starting bankroll and cups sold.
   * Normalized per day so 7 / 10 / 14 day runs compare fairly.
   * Holding the starting cash with zero sales → 0. A losing run floors at 0.
   */
  function computeScore(opts) {
    var days = Math.max(1, opts.days | 0);
    var netProfitCents = opts.netProfitCents | 0;
    var totalSold = opts.totalSold | 0;
    var profitPerDay = netProfitCents / days;
    var soldPerDay = totalSold / days;
    return Math.max(0, Math.round(profitPerDay + soldPerDay * SCORE_CUP_BONUS));
  }

  function createGame(options) {
    options = options || {};
    var seed = (options.seed >>> 0) || 1;
    var days = clampDays(options.days == null ? 7 : options.days);
    var lang = options.lang === "es" ? "es" : "en";
    var rng = createRng(seed);

    var forecast = [];
    for (var i = 0; i < days; i++) {
      forecast.push({
        day: i + 1,
        weather: pick(rng, WEATHER),
        event: pick(rng, EVENTS),
      });
    }

    var state = {
      seed: seed,
      days: days,
      lang: lang,
      dayIndex: 0,
      cashCents: STARTING_CASH,
      startingCashCents: STARTING_CASH,
      inventory: { lemons: 0, sugar: 0, cups: 0 },
      history: [],
      forecast: forecast,
      finished: false,
      rng: rng,
    };

    function todayCard() {
      return state.forecast[state.dayIndex];
    }

    function labelOf(obj) {
      return obj.label[state.lang] || obj.label.en;
    }

    function setLang(next) {
      state.lang = next === "es" ? "es" : "en";
      for (var i = 0; i < state.history.length; i++) {
        state.history[i].lesson = moneyLesson(state.history[i], state.lang);
        state.history[i].weatherLabel = labelOf(state.history[i].weather);
        state.history[i].eventLabel = labelOf(state.history[i].event);
      }
      return state.lang;
    }

    function buy(order) {
      if (state.finished) {
        return { ok: false, error: "game over" };
      }
      var result = affordPurchase(state.cashCents, order || {});
      state.cashCents = result.cashAfter;
      state.inventory.lemons += result.purchase.lemons;
      state.inventory.sugar += result.purchase.sugar;
      state.inventory.cups += result.purchase.cups;
      return {
        ok: true,
        purchase: result.purchase,
        cashCents: state.cashCents,
        cash: state.cashCents,
        inventory: Object.assign({}, state.inventory),
        capped: !!result.capped,
      };
    }

    function runDay(priceDollars) {
      if (state.finished) {
        return { ok: false, error: "game over" };
      }
      var card = todayCard();
      var priceCents = clampPriceCents(toCents(priceDollars));
      var makeable = inventoryCups(state.inventory);
      var customersWanted = demandCustomers(priceCents, card.weather, card.event, state.rng);
      var sold = Math.min(makeable, customersWanted);
      var revenueCents = sold * priceCents;
      var costsCents = sold * (COSTS.lemon + COSTS.sugar + COSTS.cup);
      var profitCents = revenueCents - costsCents;
      state.cashCents = state.cashCents + revenueCents;

      state.inventory.lemons -= sold;
      state.inventory.sugar -= sold;
      state.inventory.cups -= sold;

      var dayResult = {
        day: card.day,
        weather: card.weather,
        event: card.event,
        weatherLabel: labelOf(card.weather),
        eventLabel: labelOf(card.event),
        priceCents: priceCents,
        price: fromCents(priceCents),
        customersWanted: customersWanted,
        makeable: makeable,
        sold: sold,
        revenueCents: revenueCents,
        costsCents: costsCents,
        profitCents: profitCents,
        balanceCents: state.cashCents,
        revenue: fromCents(revenueCents),
        costs: fromCents(costsCents),
        profit: fromCents(profitCents),
        balance: fromCents(state.cashCents),
        inventoryAfter: Object.assign({}, state.inventory),
      };
      dayResult.lesson = moneyLesson(dayResult, state.lang);
      state.history.push(dayResult);
      state.dayIndex += 1;
      if (state.dayIndex >= state.days) {
        state.finished = true;
      }
      return {
        ok: true,
        day: dayResult,
        finished: state.finished,
        summary: state.finished ? summarize() : null,
      };
    }

    function summarize() {
      var totalRevenueCents = 0;
      var totalCostsCents = 0;
      var totalSold = 0;
      var stockouts = 0;
      var unsoldWaste = 0;
      for (var i = 0; i < state.history.length; i++) {
        var h = state.history[i];
        totalRevenueCents += h.revenueCents;
        totalCostsCents += h.costsCents;
        totalSold += h.sold;
        if (h.customersWanted > h.makeable) stockouts += 1;
        unsoldWaste += Math.max(0, h.makeable - h.sold);
      }
      var netProfitCents = state.cashCents - state.startingCashCents;
      var summary = {
        seed: state.seed,
        days: state.days,
        startingCashCents: state.startingCashCents,
        endingCashCents: state.cashCents,
        netProfitCents: netProfitCents,
        startingCash: fromCents(state.startingCashCents),
        endingCash: fromCents(state.cashCents),
        netProfit: fromCents(netProfitCents),
        totalRevenueCents: totalRevenueCents,
        totalCostsCents: totalCostsCents,
        totalRevenue: fromCents(totalRevenueCents),
        totalCosts: fromCents(totalCostsCents),
        totalSold: totalSold,
        stockouts: stockouts,
        unsoldWaste: unsoldWaste,
        score: computeScore({
          netProfitCents: netProfitCents,
          totalSold: totalSold,
          days: state.days,
        }),
      };
      summary.takeaway = endTakeaway(summary, state.lang);
      return summary;
    }

    function getState() {
      var today = state.finished ? null : todayCard();
      return {
        seed: state.seed,
        days: state.days,
        lang: state.lang,
        dayNumber: Math.min(state.dayIndex + 1, state.days),
        dayIndex: state.dayIndex,
        cashCents: state.cashCents,
        startingCashCents: state.startingCashCents,
        cash: fromCents(state.cashCents),
        startingCash: fromCents(state.startingCashCents),
        inventory: Object.assign({}, state.inventory),
        makeable: inventoryCups(state.inventory),
        today: today
          ? {
              day: today.day,
              weather: today.weather,
              event: today.event,
              weatherLabel: labelOf(today.weather),
              eventLabel: labelOf(today.event),
            }
          : null,
        history: state.history.slice(),
        finished: state.finished,
        costs: COSTS,
        priceBounds: {
          minCents: MIN_PRICE,
          maxCents: MAX_PRICE,
          idealCents: IDEAL_PRICE,
          min: fromCents(MIN_PRICE),
          max: fromCents(MAX_PRICE),
          ideal: fromCents(IDEAL_PRICE),
        },
      };
    }

    return {
      buy: buy,
      runDay: runDay,
      getState: getState,
      summarize: summarize,
      setLang: setLang,
    };
  }

  return {
    COSTS: COSTS,
    STARTING_CASH: STARTING_CASH,
    MIN_DAYS: MIN_DAYS,
    MAX_DAYS: MAX_DAYS,
    MIN_PRICE: MIN_PRICE,
    MAX_PRICE: MAX_PRICE,
    IDEAL_PRICE: IDEAL_PRICE,
    SCORE_CUP_BONUS: SCORE_CUP_BONUS,
    WEATHER: WEATHER,
    EVENTS: EVENTS,
    createRng: createRng,
    createGame: createGame,
    affordPurchase: affordPurchase,
    purchaseCost: purchaseCost,
    demandCustomers: demandCustomers,
    inventoryCups: inventoryCups,
    clampPrice: clampPrice,
    clampPriceCents: clampPriceCents,
    clampDays: clampDays,
    toCents: toCents,
    fromCents: fromCents,
    formatMoney: formatMoney,
    computeScore: computeScore,
    moneyLesson: moneyLesson,
  };
});
