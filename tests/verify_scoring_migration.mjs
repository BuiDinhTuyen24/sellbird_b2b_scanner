// Optional SQL verification: PGlite 0.6.3, Node 20+, full Git history.
// PGLITE_MODULE may point to a local PGlite install; production stays Python/httpx.
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import assert from 'node:assert/strict';

const moduleUrl = import.meta.resolve(process.env.PGLITE_MODULE || '../artifacts/pg_validation/package/dist/index.js');
const { PGlite } = await import(moduleUrl);
const packageVersion = JSON.parse(await readFile(new URL('../package.json',moduleUrl),'utf8')).version;
assert.equal(packageVersion,'0.6.3','Use the verified dev-only PGlite version');

const root = new URL('../', import.meta.url);
const read = async path => readFile(new URL(path, root), 'utf8');
const payloads = JSON.parse(await read('tests/fixtures/persistence/scoring_checkpoint_payloads.json'));
const sql = await Promise.all(['001_initial_schema.sql','002_checkpoint_and_contract_alignment.sql','003_scoring_checkpoint.sql'].map(name => read('sql/'+name)));
const tests = [];
const passed = name => { tests.push(name); console.log('PASS '+name); };
async function setup(pg) {
  await pg.exec('CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role;');
}
async function rpc(pg, payload) {
  return (await pg.query('SELECT public.persist_detection_checkpoint($1::JSONB, $2::JSONB) AS result',
    [JSON.stringify(payload.p_page), JSON.stringify(payload.p_signals)])).rows[0].result;
}
async function snapshot(pg) {
  return JSON.stringify((await pg.query(`SELECT
    (SELECT jsonb_agg(to_jsonb(p) ORDER BY page_id) FROM public.website_pages p) AS pages,
    (SELECT jsonb_agg(to_jsonb(s) ORDER BY signal_id) FROM public.training_signals s) AS signals`)).rows[0]);
}
const pg = new PGlite();
try {
  await setup(pg);
  for (const migration of sql) await pg.exec(migration);
  await pg.exec(sql[2]);
  passed('fresh schema migrations 001/002/003 and rerunnable 003');
  await pg.query('INSERT INTO public.companies (company_id,company_name,normalized_domain,official_url) VALUES ($1,$2,$3,$4)',
    ['c1','Example','example.com','https://example.com']);
  assert.deepEqual(await rpc(pg,payloads.base), {page_id:payloads.base.p_page.page_id,signals_written:1});
  const stored = (await pg.query('SELECT scoring_output,detection_output FROM public.website_pages')).rows[0];
  assert.deepEqual(stored.scoring_output,payloads.base.p_page.scoring_output);
  assert.deepEqual(stored.detection_output,payloads.base.p_page.detection_output);
  const signal = (await pg.query('SELECT score,score_components,score_explanation FROM public.current_training_signals')).rows[0];
  assert.equal(signal.score,payloads.base.p_signals[0].score);
  assert.deepEqual(signal.score_components,payloads.base.p_signals[0].score_components);
  passed('RPC writes scores, Detection JSON and source-bound current signal');
  const firstStamp = stored.scoring_output.scored_at;
  await rpc(pg,payloads.base);
  assert.equal((await pg.query('SELECT count(*)::int AS n FROM public.training_signals')).rows[0].n,1);
  assert.equal((await pg.query("SELECT scoring_output->>'scored_at' AS stamp FROM public.website_pages")).rows[0].stamp,firstStamp);
  passed('idempotent upsert preserves original scoring timestamp');
  const before = await snapshot(pg);
  const broken = structuredClone(payloads.replacement);
  broken.p_signals[1].score = 1000;
  await assert.rejects(() => rpc(pg,broken), /check constraint/i);
  assert.equal(await snapshot(pg),before);
  passed('real constraint failure on second signal rolls back page, score and first signal');
  const mismatch = structuredClone(payloads.base);
  mismatch.p_signals[0].processing_key = 'wrong-source-key';
  await assert.rejects(() => rpc(pg,mismatch), /source does not match checkpoint/i);
  assert.equal(await snapshot(pg),before);
  passed('source binding failure rolls back the entire RPC');
  const wrongId = structuredClone(payloads.base);
  wrongId.p_page.page_id = 'changed-primary-key';
  wrongId.p_page.detection_output.page_id = 'changed-primary-key';
  wrongId.p_signals = [];
  await assert.rejects(() => rpc(pg,wrongId), /identity requires migration review/i);
  assert.equal(await snapshot(pg),before);
  passed('legacy page identity mismatch does not rewrite primary keys');
  await rpc(pg,payloads.empty);
  assert.equal((await pg.query('SELECT count(*)::int AS n FROM public.current_training_signals')).rows[0].n,0);
  assert.equal((await pg.query('SELECT count(*)::int AS n FROM public.training_signals')).rows[0].n,1);
  passed('obsolete signal is hidden while historical row is retained');
  for (const role of ['anon','authenticated']) {
    await pg.exec('SET ROLE '+role);
    try {
      await assert.rejects(() => rpc(pg,payloads.base), /permission denied/i);
      await assert.rejects(() => pg.query('SELECT * FROM public.current_training_signals'), /permission denied/i);
    } finally { await pg.exec('RESET ROLE'); }
  }
  await pg.exec('GRANT USAGE ON SCHEMA public TO service_role; GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO service_role; SET ROLE service_role;');
  await rpc(pg,payloads.base);
  await pg.exec('RESET ROLE');
  assert.equal((await pg.query("SELECT prosecdef FROM pg_proc WHERE proname='persist_detection_checkpoint'")).rows[0].prosecdef,false);
  passed('anon/authenticated denied; service role RPC uses caller privileges');
} finally { await pg.close(); }

for (const confidence of ['0.75','high']) {
  const legacy = new PGlite();
  try {
    await setup(legacy);
    await legacy.exec(execFileSync('git', ['show', 'e0b4748:sql/001_initial_schema.sql'], { cwd:fileURLToPath(root), encoding:'utf8' }));
    await legacy.exec(`INSERT INTO public.companies (company_id,company_name,normalized_domain,official_url) VALUES ('legacy-c','Legacy','legacy.example','https://legacy.example');
      INSERT INTO public.website_pages (page_id,company_id,url,canonical_url) VALUES ('legacy-p','legacy-c','https://legacy.example/news','https://legacy.example/news');`);
    await legacy.query(`INSERT INTO public.training_signals (signal_id,company_id,page_id,intent,evidence_quote,evidence_hash,confidence)
      VALUES ('legacy-s','legacy-c','legacy-p','looking_for_provider','legacy quote','legacy-hash',$1)`,[confidence]);
    await legacy.exec(sql[1]);
    if (confidence === '0.75') {
      await legacy.exec(sql[2]);
      assert.equal((await legacy.query('SELECT confidence FROM public.training_signals')).rows[0].confidence,0.75);
      assert.equal((await legacy.query("SELECT data_type FROM information_schema.columns WHERE table_schema='public' AND table_name='training_signals' AND column_name='confidence'")).rows[0].data_type,'double precision');
      passed('legacy TEXT numeric confidence migrates without losing its value');
      await legacy.query('INSERT INTO public.companies (company_id,company_name,normalized_domain,official_url) VALUES ($1,$2,$3,$4)',
        ['c1','Example','example.com','https://example.com']);
      await rpc(legacy,payloads.base);
      assert.equal((await legacy.query('SELECT count(*)::int AS n FROM public.current_training_signals')).rows[0].n,1);
      assert.equal((await legacy.query("SELECT confidence FROM public.training_signals WHERE signal_id='legacy-s'")).rows[0].confidence,0.75);
      passed('upgraded legacy schema accepts scored RPC writes and keeps historical rows');
    } else {
      await assert.rejects(() => legacy.exec(sql[2]), /manual review/i);
      await legacy.exec('ROLLBACK');
      assert.equal((await legacy.query('SELECT confidence FROM public.training_signals')).rows[0].confidence,'high');
      assert.equal((await legacy.query("SELECT count(*)::int AS n FROM information_schema.columns WHERE table_schema='public' AND table_name='website_pages' AND column_name='scoring_output'")).rows[0].n,0);
      passed('legacy textual confidence aborts migration and preserves all original data');
    }
  } finally { await legacy.close(); }
}
await mkdir(new URL('artifacts/pg_validation/', root), { recursive:true });
await writeFile(new URL('artifacts/pg_validation/sql_validation_report.json',root),JSON.stringify({
  engine:'PGlite PostgreSQL WASM', package_version:packageVersion, scope:'local synthetic data only; not Supabase acceptance',
  passed:tests.length, tests, checked_at:new Date().toISOString()
},null,2)+'\n');
console.log('SQL checks passed: '+tests.length);
