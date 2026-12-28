import slow from '../../results/engine_latency.json'
import fast from '../../results/engine_latency_fast.json'
import stress from '../../results/engine_stress.json'
import { Bars } from './charts'
const tests = Object.values(import.meta.glob('../../tests/**/*.py', { query: '?raw', import: 'default', eager: true })).join('').match(/^\s*def test_/gm).length
const m = v => (v / 1e6).toFixed(1) + 'M'

export default function Pitch() {
  return <section id="summary"><h2>The project in one minute</h2>
    <div className="stats"><div><b>{m(fast.ops_per_second)}</b>order book operations a second, synthetic workload</div><div><b>{(fast.ops_per_second / slow.ops_per_second).toFixed(1)}×</b>faster than the first version</div><div><b>{fast.allocations_in_timed_loop}</b>allocations in the timed loop</div><div><b>{tests}</b>test functions</div></div>
    <h3>Tail latency of the fast book, nanoseconds per operation</h3>
    <Bars items={Object.entries(fast.latency_ns_median_of_runs).map(([k, v]) => [k.replace('_', '.'), v])} />
    <p className="note">Median of {fast.runs} runs on a synthetic workload. Timer cost is included in these figures.</p>
    <h3>Is the fast book correct?</h3><p>It matched a simple reference book step by step on {(stress.differential_seeds * stress.steps_per_seed).toLocaleString()} random operations across {stress.differential_seeds.toLocaleString()} seeds, and {stress.sanitizer_seeds} of those seeds also ran clean under address and undefined-behaviour sanitizers.</p>
    <div className="two">
      <div><h3>Question</h3><p>If two stocks moved together before, does that last long enough to trade after costs?</p>
        <h3>Finding</h3><p>The distance method beat random timing (p = 0.03), but its deflated Sharpe is 0.37 against a bar of 0.95. So I do not claim an edge.</p>
        <h3>What went wrong</h3><p>Fixing hedge sizing cut the distance method's Sharpe from 0.85 to 0.46. A pair selection bug was found after the holdout had been run, so the holdout is void and I make no out-of-sample claim.</p></div>
      <div><h3>Order book throughput, operations a second</h3><Bars items={[['first version', slow.ops_per_second], ['fast version', fast.ops_per_second]]} />
        <p className="note">Same seed and workload. Timer overhead was not measured separately.</p>
        <div className="tabs"><a className="card" href="#book">Trade on the book</a><a className="card" href="#mix">Test for luck</a><a className="card" href="#code">Read the code</a><a className="card" href="https://github.com/RidhimaKulashriz/QUANT">GitHub</a></div></div></div></section>
}
