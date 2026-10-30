import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { decode } from 'cbor-x';
import { createWorld } from '@workflow/world-local';
import { mintedSpecVersion } from '@workflow/world';
import { startServer } from '@workflow/web/server';

const dataDir = await mkdtemp(path.join(tmpdir(), 'workflow-web-poc-'));
const canary = `private-workflow-${crypto.randomBytes(8).toString('hex')}`;

Object.assign(process.env, {
  WORKFLOW_TARGET_WORLD: 'local',
  WORKFLOW_LOCAL_DATA_DIR: dataDir,
  WORKFLOW_LOCAL_RECOVER_ACTIVE_RUNS: 'false',
});

const owner = createWorld({ dataDir, recoverActiveRuns: false });
let server;

async function rpc(host, port, method, params, authorization) {
  const headers = { 'content-type': 'text/plain' };
  if (authorization) headers.authorization = authorization;

  const response = await fetch(`http://${host}:${port}/api/rpc`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ method, params }),
  });
  const body = decode(new Uint8Array(await response.arrayBuffer()));
  return { status: response.status, body };
}

try {
  const created = await owner.events.create(null, {
    eventType: 'run_created',
    specVersion: mintedSpecVersion(),
    eventData: {
      deploymentId: 'deployment-private',
      workflowName: canary,
      input: new Uint8Array([0x53, 0x45, 0x43, 0x52, 0x45, 0x54]),
    },
  });
  const runId = created.run.runId;
  await owner.events.create(runId, {
    eventType: 'run_started',
    specVersion: mintedSpecVersion(),
    eventData: {},
  });
  const before = await owner.runs.get(runId);

  server = await startServer(0);
  const address = server.node.server.address();
  if (!address || typeof address === 'string') {
    throw new Error('Could not resolve the listening address');
  }

  const lanAddress = Object.values(os.networkInterfaces())
    .flat()
    .filter(Boolean)
    .find((entry) => entry.family === 'IPv4' && !entry.internal)?.address;
  if (!lanAddress) {
    throw new Error('No non-loopback IPv4 interface is available for the LAN control');
  }

  const unauthenticatedRead = await rpc(lanAddress, address.port, 'fetchRun', {
    worldEnv: {},
    runId,
    resolveData: 'none',
  });
  const invalidAuthRead = await rpc(
    lanAddress,
    address.port,
    'fetchRun',
    { worldEnv: {}, runId, resolveData: 'none' },
    'Bearer deliberately-invalid'
  );
  const unauthenticatedCancel = await rpc(
    lanAddress,
    address.port,
    'cancelRun',
    { worldEnv: {}, runId }
  );
  const after = await owner.runs.get(runId);

  const evidence = {
    packageVersions: {
      workflowWeb: '5.0.6',
      workflowWorld: '5.0.5',
      workflowWorldLocal: '5.1.2',
    },
    serverAdvertisedUrl: server.url,
    boundAddress: address,
    attackerInterface: lanAddress,
    runId,
    controls: {
      victimStatusBefore: before.status,
      requestContainedNoCookie: true,
      unauthenticatedRequestContainedNoAuthorization: true,
      invalidAuthorizationWasRejected: invalidAuthRead.status === 401 || invalidAuthRead.status === 403,
    },
    observations: {
      unauthenticatedLanReadHttpStatus: unauthenticatedRead.status,
      unauthenticatedLanReadSucceeded: unauthenticatedRead.body?.success === true,
      unauthenticatedLanReadRecoveredCanary:
        unauthenticatedRead.body?.data?.workflowName === canary,
      invalidAuthorizationReadSucceeded: invalidAuthRead.body?.success === true,
      unauthenticatedLanCancelHttpStatus: unauthenticatedCancel.status,
      unauthenticatedLanCancelSucceeded:
        unauthenticatedCancel.body?.success === true,
      victimStatusAfter: after.status,
      victimRunWasCancelled: after.status === 'cancelled',
    },
  };

  console.log(JSON.stringify(evidence, null, 2));

  const passed =
    (address.address === '::' || address.address === '0.0.0.0') &&
    before.status === 'running' &&
    unauthenticatedRead.status === 200 &&
    unauthenticatedRead.body?.success === true &&
    unauthenticatedRead.body?.data?.workflowName === canary &&
    invalidAuthRead.body?.success === true &&
    unauthenticatedCancel.status === 200 &&
    unauthenticatedCancel.body?.success === true &&
    after.status === 'cancelled';

  if (!passed) process.exitCode = 1;
} finally {
  if (server) await server.close();
  await owner.close();
  await rm(dataDir, { recursive: true, force: true });
}
