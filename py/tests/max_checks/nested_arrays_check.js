/*
nested_arrays_check.js — can a v8 box put a matrix (an array of arrays) in a Max dictionary, and
does it reach Python as one through [bachmcp.shmdict]? (nested_arrays_check.maxpat)

bang: one dictionary, the same matrix [[1, 2, 3], [4, 5, 6]] under one key per way of writing it:
  parsed         Dict.parse of the JSON text (what [bachmcp.mask.2d] does now)
  js_nested      Dict.set with a plain JS array of arrays
  maxarray_parse a MaxArray, .parse of the JSON text
  maxarray_rows  a MaxArray of MaxArrays (new MaxArray(row, row))
  maxarray_set   an empty MaxArray, .set(row, row)
Each way is tried alone: one that throws is posted and left out. The Max window gets, for each key,
what Dict.get gives back; then the dictionary goes out: dictionary <name>.
*/

autowatch = 1;
inlets = 1;
outlets = 1;

const MATRIX = [[1, 2, 3], [4, 5, 6]];
const d = new Dict("nested_arrays_check");

function attempt(key, fn) {
  try {
    fn();
    let back;
    try {
      back = d.get(key);
      back = back && typeof back.stringify === "function" ? back.stringify() : JSON.stringify(back);
    } catch (e) {
      back = "(get failed: " + e.message + ")";
    }
    let kind;
    try {
      const v = d.get(key);
      const inner = v && v.length !== undefined ? v[0] : undefined;
      const what = (x) => x instanceof MaxArray ? "MaxArray" : Array.isArray(x) ? "JS array" : typeof x;
      kind = what(v) + (inner !== undefined ? ", its first element: " + what(inner) : "");
    } catch (e) {
      kind = "(type unknown: " + e.message + ")";
    }
    post(key + ": " + back + "   [" + kind + "]\n");
  } catch (e) {
    post(key + ": FAILED " + e.message + "\n");
  }
}

function bang() {
  d.clear();
  attempt("parsed", () => d.parse(JSON.stringify({ parsed: MATRIX })));
  attempt("js_nested", () => d.set("js_nested", MATRIX));
  attempt("maxarray_parse", () => {
    const a = new MaxArray();
    a.parse(JSON.stringify(MATRIX));
    d.set("maxarray_parse", a);
  });
  attempt("maxarray_rows", () => {
    const rows = MATRIX.map((r) => new MaxArray(...r));
    d.set("maxarray_rows", new MaxArray(...rows));
  });
  attempt("maxarray_set", () => {
    const a = new MaxArray();
    a.set(...MATRIX.map((r) => new MaxArray(...r)));
    d.set("maxarray_set", a);
  });
  post("the whole dictionary: " + d.stringify() + "\n");
  outlet(0, "dictionary", d.name);
}

/** make: the patch's message box, the same as bang. */
function make() { bang(); }
