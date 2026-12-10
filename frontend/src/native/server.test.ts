import { describe, expect, it } from 'vitest';
import { findMove, hasUpdate, type AppInfo } from './server';

const HERE = 'http://10.0.0.5:8080';
const THERE = 'http://10.0.0.9';
const info = (server: string, latest_apk = 0, apk_url = ''): AppInfo => ({ server, latest_apk, apk_url });

/** A pretend network, where each address names the server it reaches. */
const network = (servers: Record<string, string>) => async (address: string) =>
  address in servers ? info(servers[address]) : null;

describe('findMove', () => {
  it('stays when the server names itself', async () => {
    expect(await findMove(HERE, info(HERE), network({}))).toBeNull();
    expect(await findMove(HERE, info(`${HERE}/`), network({}))).toBeNull();
  });

  it('moves when the new server agrees', async () => {
    expect(await findMove(HERE, info(THERE), network({ [THERE]: THERE }))).toBe(THERE);
    expect(await findMove(HERE, info(`${THERE}/`), network({ [THERE]: `${THERE}/` }))).toBe(THERE);
  });

  it("stays when the new address doesn't answer, such as after a typo", async () => {
    expect(await findMove(HERE, info('http://10.0.0.99'), network({ [THERE]: THERE }))).toBeNull();
  });

  it('stays when the new address names somewhere else again', async () => {
    expect(await findMove(HERE, info(THERE), network({ [THERE]: 'http://10.0.0.10' }))).toBeNull();
  });

  it('only moves to a bare address', async () => {
    for (const bad of ['', 'not an address', 'javascript:alert(1)', `${THERE}/login`, `${THERE}?x=1`, 'ftp://10.0.0.9']) {
      expect(await findMove(HERE, info(bad), network({ [bad]: bad }))).toBeNull();
    }
  });
});

describe('hasUpdate', () => {
  const newer = info(HERE, 3, `${HERE}/downloads/niser-app.apk`);

  it('offers a newer APK', () => {
    expect(hasUpdate(newer, 2, 0)).toBe(true);
  });

  it("doesn't offer this one or an older one", () => {
    expect(hasUpdate(newer, 3, 0)).toBe(false);
    expect(hasUpdate(newer, 4, 0)).toBe(false);
  });

  it('stays quiet once that version is dismissed, until the next', () => {
    expect(hasUpdate(newer, 2, 3)).toBe(false);
    expect(hasUpdate(info(HERE, 4, newer.apk_url), 2, 3)).toBe(true);
  });

  it('needs an answer and somewhere to get it', () => {
    expect(hasUpdate(null, 2, 0)).toBe(false);
    expect(hasUpdate(info(HERE, 3, ''), 2, 0)).toBe(false);
  });

  it("doesn't offer anything before the app knows its own version", () => {
    expect(hasUpdate(newer, Infinity, 0)).toBe(false);
  });
});
