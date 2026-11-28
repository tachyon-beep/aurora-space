// Run with node benches/tunnel/calibration.mjs. Referee-only synthetic fixtures
// from docs/interfaces/crew-transfer.md. All readings in hundredths of psi.
// These cases assume the full settled, isolated 60 s hold and valid gauges.
import assert from 'node:assert/strict';

function classify(start, end) {
  const tunnel = ({ cabin, differential }) => cabin - differential;
  const loss = tunnel(start) - tunnel(end);
  const uncertainty = 4; // Four face readings, each bounded by one unit.
  if (loss + uncertainty <= 10) return 'pass';
  if (loss - uncertainty > 10) return 'fail';
  return 'inconclusive';
}

const start = { cabin: 550, differential: 300 };
for (const [cabin, differential, expected] of [
  [550, 300, 'pass'], [550, 320, 'fail'], [550, 310, 'inconclusive'],
  [560, 310, 'pass'], // The cabin reference changed during the hold.
  [550, 306, 'pass'], [550, 314, 'inconclusive'], [550, 315, 'fail'],
]) {
  assert.equal(classify(start, { cabin, differential }), expected);
}
console.log('Seven tunnel pressure calibration cases passed.');
