#!/usr/bin/env node
import { parseArgs } from 'node:util';
import { main } from '../src/index.js';

try {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      yes: { type: 'boolean', short: 'y' },
      module: { type: 'string' },
      slug: { type: 'string' },
      'skip-git': { type: 'boolean' },
      'skip-go-mod-tidy': { type: 'boolean' },
    },
  });
  if (positionals.length > 1 || (values.yes && (!positionals[0] || !values.module))) {
    throw new Error('Usage: create-go-react-app <directory> --yes --module <go-module> [--slug <slug>]');
  }
  if (!values.yes && (values.slug !== undefined || values.module !== undefined)) {
    throw new Error('--slug and --module require --yes');
  }
  await main(positionals[0], values);
} catch (err) {
  console.error(err.message || err);
  process.exitCode = 1;
}
