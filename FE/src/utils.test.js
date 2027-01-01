import test from "node:test";
import assert from "node:assert/strict";

import { stockLevel, toLocalInput } from "./utils.js";

test("stockLevel marks stock at or below the alert threshold", () => {
  assert.equal(stockLevel(5), "low");
  assert.equal(stockLevel(0), "low");
  assert.equal(stockLevel(6), "normal");
});

test("toLocalInput returns an empty value for missing dates", () => {
  assert.equal(toLocalInput(null), "");
});
