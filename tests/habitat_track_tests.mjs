#!/usr/bin/env node
/**
 * r49z-129 单测：全场速度 / 蚕数 的关键帧轨道（真源函数抽取版）
 *
 * 钉住四件事：
 *   T1 没有轨道时，行为必须逐位等于旧公式（老工程一帧都不许变）。
 *   T2 有轨道时，进度按 ∫速度 dt 推进；线性段积分要准到浮点噪声，缓动段按 8 段梯形近似。
 *   T3 蚕数轨道只决定「放到第几层丝」，换算 = round(层数 × 档 / 织的档)，档 ≥ 织的档就全放。
 *   T4 存/读档都必须带上这两条轨道 —— 本轮真出过的病：代码写进了撤销快照，
 *      却漏在 exportHabitat / importHabitat 里，结果「打好的键一存一开就没了」。
 *
 * 函数是从 docs/index.html 里抽出来跑的（花括号配对 + new Function），不是抄一份镜像。
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const ROOT = path.resolve(new URL('.', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'), '..');
const SRC = process.env.HABITAT_SRC || path.join(ROOT, 'docs', 'index.html');
const src = fs.readFileSync(SRC, 'utf8');

function grab(name) {
  const at = src.indexOf('function ' + name + '(');
  assert.ok(at > 0, '找不到 function ' + name + '()');
  let i = src.indexOf('{', at), depth = 0;
  for (let j = i; j < src.length; j++) {
    const ch = src[j];
    if (ch === '{') depth++;
    else if (ch === '}') {
      depth--;
      if (depth === 0) return new Function('return (' + src.slice(at, j + 1) + ')')();
    }
  }
  throw new Error(name + ' 的花括号没闭合');
}
function grabWith(name, deps) {
  const at = src.indexOf('function ' + name + '(');
  assert.ok(at > 0, '找不到 function ' + name + '()');
  let i = src.indexOf('{', at), depth = 0;
  for (let j = i; j < src.length; j++) {
    const ch = src[j];
    if (ch === '{') depth++;
    else if (ch === '}') {
      depth--;
      if (depth === 0) {
        const keys = Object.keys(deps);
        return new Function(keys.join(','), 'return (' + src.slice(at, j + 1) + ')')(...keys.map(k => deps[k]));
      }
    }
  }
  throw new Error(name + ' 的花括号没闭合');
}

// ── 抽取：注入一个假 habitat / tl，其余依赖按真实实现逐个接起来 ──
const habitat = { speedTrack: [], wormTrack: [] };
const TL = { speed: 0.055, mode: 'all', interval: 2 };
const tl = () => TL;

const seqEase01 = grab('seqEase01');
const habTrackKeys = grabWith('habTrackKeys', { habitat });
const habKeySample = grabWith('habKeySample', { seqEase01 });
const speedSegInt = grabWith('speedSegInt', { seqEase01 });
const speedKeysSorted = grabWith('speedKeysSorted', { habTrackKeys });
const speedIntAt = grabWith('speedIntAt', {
  habTrackKeys, tl, speedKeysSorted, speedSegInt,
  __spdMemo: { sig: '', tkey: '', val: 0 },
});
const wormLevelAt = grabWith('wormLevelAt', { habTrackKeys, habKeySample });

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, msg + '（得到 ' + a + '，期望 ' + b + '±' + tol + '）');

// ── T1：没有轨道 = 旧公式 ──
{
  habitat.speedTrack = []; habitat.wormTrack = [];
  near(speedIntAt(7.25), 0.055 * 7.25, 1e-12, '没有速度轨道时 ∫ 必须等于「全场速度 × t」');
  near(speedIntAt(0), 0, 1e-12, 't=0 时积分为 0');
  assert.equal(habKeySample([], 3, 0.42), 0.42, '空轨道取样必须回落到默认值');
  assert.equal(habKeySample([{ t: 3, v: 0.9 }], 0, 0.42), 0.9, '单键轨道任何时刻都是这一键的值');
  assert.equal(wormLevelAt(10), null, '没有蚕数轨道时返回 null（各块用自己的每格蚕数）');
  assert.equal(
    grabWith('wormBandCap', { wormLevelAt, wormTimeFor: () => 10 })({ bandInfo: { n: 8, count: 100 } }, {}),
    0, '没有蚕数轨道 → 不裁丝');
}

// ── T2：线性段积分 ──
{
  habitat.speedTrack = [
    { t: 0, v: 0.02, e: 'linear' },
    { t: 20, v: 0.4, e: 'linear' },
  ];
  const V = (t) => 0.02 + 0.38 * (t / 20);
  near(speedIntAt(10), (0.02 + V(10)) / 2 * 10, 1e-9, '线性段 t=10 的面积');
  near(speedIntAt(10), 1.15, 1e-9, '线性段 t=10 = 1.15');
  near(speedIntAt(20), 4.2, 1e-9, '线性段走完 = 4.2');
  near(speedIntAt(30), 4.2 + 0.4 * 10, 1e-9, '末键之后按末键值匀速延长');
  near(speedIntAt(2), (0.02 + V(2)) / 2 * 2, 1e-9, '线性段 t=2 的面积');
  // 首键之前：按首键值匀速（不然开头会跳一下）
  habitat.speedTrack = [{ t: 5, v: 0.1, e: 'linear' }, { t: 9, v: 0.5, e: 'linear' }];
  near(speedIntAt(2), 0.2, 1e-12, '首键之前按首键值匀速');
  // 常量单键轨道 ≡ 没有轨道
  habitat.speedTrack = [{ t: 0, v: 0.055, e: 'linear' }];
  near(speedIntAt(12), 0.055 * 12, 1e-12, '常量单键轨道应与「全场速度」完全等价');
}

// ── T2b：缓动段积分（8 段梯形近似）──
{
  habitat.speedTrack = [
    { t: 0, v: 0.02, e: 'inout' },
    { t: 20, v: 0.4, e: 'inout' },
  ];
  // 缓入缓出关于中点对称 → 全程面积不变，但前半段更慢（S 形前段低于线性）
  near(speedIntAt(20), 4.2, 2e-3, '缓入缓出的全程面积应与线性一致');
  const half = speedIntAt(10);
  near(half, 0.2 + 0.38 * 20 * 0.09375, 5e-3, '缓入缓出前半段面积 = 0.2 + 0.38×20×0.09375');
  assert.ok(half < 1.15 - 0.1, '缓入缓出前半段应明显慢于线性（S 形前段压着走），实际 ' + half);
  // step（阶梯）：整段按起点值，等于矩形
  habitat.speedTrack = [
    { t: 0, v: 0.1, e: 'step' },
    { t: 10, v: 0.9, e: 'step' },
  ];
  near(speedIntAt(10), 1.0, 1e-9, '阶梯缓动 = 按起点值铺满整段（0.1×10）');
}

// ── T3：蚕数档与按层裁丝 ──
{
  habitat.speedTrack = [];
  habitat.wormTrack = [
    { t: 0, v: 2, e: 'linear' },
    { t: 20, v: 8, e: 'linear' },
  ];
  assert.equal(wormLevelAt(0), 2, 't=0 → 2 只/格');
  assert.equal(wormLevelAt(20), 8, 't=20 → 8 只/格');
  assert.equal(wormLevelAt(10), 5, 't=10 插值到 5');
  assert.equal(wormLevelAt(2), 3, 't=2 插值 2.6 → 取整 3');
  assert.equal(wormLevelAt(-5), 2, '首键之前取首键值');
  assert.equal(wormLevelAt(99), 8, '末键之后取末键值');
  habitat.wormTrack = [{ t: 0, v: 30, e: 'linear' }];
  assert.equal(wormLevelAt(1), 12, '档位上限 12');
  habitat.wormTrack = [{ t: 0, v: 0.2, e: 'linear' }];
  assert.equal(wormLevelAt(1), 1, '档位下限 1');
  habitat.wormTrack = [
    { t: 0, v: 2, e: 'linear' },
    { t: 20, v: 8, e: 'linear' },
  ];

  const capOf = (bandInfo, t) => grabWith('wormBandCap', { wormLevelAt, wormTimeFor: () => t })({ bandInfo }, {});
  assert.equal(capOf({ n: 8, count: 100 }, 20), 0, '档 = 织的档 → 全放（0 表示不裁）');
  assert.equal(capOf({ n: 8, count: 100 }, 10), 63, '档 5 / 织 8，100 层 → 放 round(100×5/8)=63 层');
  assert.equal(capOf({ n: 8, count: 100 }, 0), 25, '档 2 / 织 8，100 层 → 放 25 层');
  assert.equal(capOf({ n: 12, count: 48 }, 0), 8, '档 2 / 织 12，48 层 → 放 8 层');
  assert.equal(capOf({ n: 12, count: 3 }, 0), 1, '层数很少也不能裁到 0 层');
  assert.equal(capOf({ n: 8, count: 0 }, 0), 0, '这套丝没有层信息 → 不裁');
  assert.equal(capOf(null, 0), 0, '没有 bandInfo → 不裁');
  habitat.wormTrack = [];
}

// ── T4：存/读档必须带这两条轨道（本轮真出过的病）──
{
  const needAtLeast = (needle, min, why) => {
    const n = src.split(needle).length - 1;
    assert.ok(n >= min, why + '（期望至少 ' + min + ' 处，实际 ' + n + ' 处）');
  };
  needAtLeast('speedTrack: Array.isArray(habitat.speedTrack)', 2,
    'exportHabitat（两份序列化）都要把速度轨道写进工程');
  needAtLeast('wormTrack: Array.isArray(habitat.wormTrack)', 2,
    'exportHabitat（两份序列化）都要把蚕数轨道写进工程');
  needAtLeast('habitat.speedTrack = Array.isArray(data.speedTrack)', 2,
    'restoreSnapshot / importHabitat 都要把速度轨道读回来');
  needAtLeast('habitat.wormTrack = Array.isArray(data.wormTrack)', 2,
    'restoreSnapshot / importHabitat 都要把蚕数轨道读回来');
  needAtLeast('speedTrack: habitat.speedTrack || []', 1, '撤销快照也要带上速度轨道');
  needAtLeast('wormTrack: habitat.wormTrack || []', 1, '撤销快照也要带上蚕数轨道');
}

// ── T4b：RED 证据 —— 这条测试在 r49z-128 上必须失败（漏了 export/import）──
{
  let old = '';
  try {
    old = execFileSync('git', ['show', 'c46b9df:docs/index.html'], { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 << 20 });
  } catch (e) { old = ''; }
  if (old) {
    const n = old.split('speedTrack: Array.isArray(habitat.speedTrack)').length - 1;
    assert.equal(n, 0, 'r49z-128 里本来就该是 0 处 —— 这条断言证明 T4 能抓住「漏存」这个病');
  }
}

console.log('habitat_track_tests OK（T1 旧行为 / T2 积分 / T3 蚕数层 / T4 读写档）');
