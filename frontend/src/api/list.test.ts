import { describe, expect, it } from "vitest";
import { unwrapList } from "./list";

describe("unwrapList", () => {
  it("returns a plain array unchanged", () => {
    expect(unwrapList([1, 2, 3])).toEqual([1, 2, 3]);
  });

  it("unwraps a paginated { results } response", () => {
    expect(unwrapList({ results: [1, 2, 3] })).toEqual([1, 2, 3]);
  });
});
