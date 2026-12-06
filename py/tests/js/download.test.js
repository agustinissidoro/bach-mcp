// bachmcp.server.download.js: what a download fetches, and where. Run: node --test "py/tests/js/*.test.js"
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("path");
const { loadCatalog, parse, soundFiles } = require("../../../javascript/server_utilities/bachmcp.server.download.js");

const catalog = loadCatalog(path.join(__dirname, "..", "..", "..", "models"));

test("a sound model, by its catalogue name or its repo, is a sound download", () => {
  assert.deepEqual(parse("laion-clap-general", catalog), { repo: "Xenova/larger_clap_general", sound: true });
  assert.deepEqual(parse("k2-fsa/sherpa-onnx-ced-base-audio-tagging-2024-04-19", catalog),
    { repo: "k2-fsa/sherpa-onnx-ced-base-audio-tagging-2024-04-19", sound: true });
});

test("a chat model is not", () => {
  assert.equal(parse("qwen3-8b", catalog).sound, undefined);
  assert.equal(parse("qwen3-8b-gguf", catalog).quant, "Q4_K_M");
});

const files = (...names) => names.map((rel) => ({ rel, size: 1 }));
const rels = (list) => list.map((f) => f.rel).sort();

test("a sound model keeps its full-precision ONNX, without the lighter copies", () => {
  assert.deepEqual(rels(soundFiles(files("README.md", ".gitattributes", "config.json", "onnx/audio_model.onnx",
    "onnx/audio_model_fp16.onnx", "onnx/audio_model_quantized.onnx", "onnx/model.onnx", "onnx/text_model.onnx",
    "tokenizer.json"))),
  ["config.json", "onnx/audio_model.onnx", "onnx/text_model.onnx", "tokenizer.json"]);
  assert.deepEqual(rels(soundFiles(files("model.onnx", "model.int8.onnx", "class_labels_indices.csv", "test_wavs/1.wav"))),
    ["class_labels_indices.csv", "model.onnx"]);
});

test("a repo with no ONNX is no sound model", () => {
  assert.deepEqual(soundFiles(files("config.json", "model.safetensors", "pytorch_model.bin")), []);
});
