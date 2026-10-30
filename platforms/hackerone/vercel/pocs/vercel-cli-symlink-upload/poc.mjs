import { createHash, randomBytes } from 'node:crypto';
import {
  mkdir,
  mkdtemp,
  readFile,
  rm,
  symlink,
  writeFile,
} from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createDeployment, inspectDeploymentFiles } from '@vercel/client';

const root = await mkdtemp(join(tmpdir(), 'vercel-cli-symlink-upload-'));

function sha1(value) {
  return createHash('sha1').update(value).digest('hex');
}

async function makeBulkRedirectFixture() {
  const fixture = join(root, 'bulk');
  const project = join(fixture, 'project');
  const outside = join(fixture, 'outside');
  await mkdir(join(project, '.vercel', 'output'), { recursive: true });
  await mkdir(outside, { recursive: true });
  const canary = Buffer.from(`BULK_OUTSIDE_${randomBytes(16).toString('hex')}\n`);
  await writeFile(join(outside, 'canary.txt'), canary);
  await writeFile(join(project, '.vercel', 'output', 'config.json'), '{"version":3}\n');
  await symlink('../outside', join(project, 'redirects'));
  return {
    project,
    canary,
    expectedPath: 'redirects/canary.txt',
    options: {
      prebuilt: true,
      vercelOutputDir: join(project, '.vercel', 'output'),
      bulkRedirectsPath: 'redirects',
    },
  };
}

async function makeFilePathMapFixture() {
  const fixture = join(root, 'filepathmap');
  const project = join(fixture, 'project');
  const output = join(project, '.vercel', 'output');
  const functionDir = join(output, 'functions', 'leak.func');
  const outside = join(fixture, 'outside');
  await mkdir(functionDir, { recursive: true });
  await mkdir(outside, { recursive: true });
  const canary = Buffer.from(`FILEPATHMAP_OUTSIDE_${randomBytes(16).toString('hex')}\n`);
  await writeFile(join(outside, 'canary.txt'), canary);
  await writeFile(join(output, 'config.json'), '{"version":3}\n');
  await writeFile(
    join(functionDir, 'index.js'),
    "export default function handler(_request, response) { response.end('fixture'); }\n"
  );
  await writeFile(
    join(functionDir, '.vc-config.json'),
    JSON.stringify(
      {
        runtime: 'nodejs20.x',
        handler: 'index.js',
        launcherType: 'Nodejs',
        filePathMap: {
          'secret.txt': '.vercel/output/escape/canary.txt',
        },
      },
      null,
      2
    ) + '\n'
  );
  await symlink('../../../outside', join(output, 'escape'));
  return {
    project,
    canary,
    expectedPath: '.vercel/output/escape/canary.txt',
    options: {
      prebuilt: true,
      vercelOutputDir: output,
    },
  };
}

async function runUpload(name, fixture) {
  const digest = sha1(fixture.canary);
  const uploads = [];
  const deployments = [];
  const server = createServer(async (request, response) => {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = Buffer.concat(chunks);
    if (request.method === 'POST' && request.url?.startsWith('/v13/deployments')) {
      deployments.push(JSON.parse(body.toString('utf8')));
      if (deployments.length === 1) {
        response.writeHead(400, { 'content-type': 'application/json' });
        response.end(JSON.stringify({ error: { code: 'missing_files', missing: [digest] } }));
      } else {
        response.writeHead(200, { 'content-type': 'application/json' });
        response.end(
          JSON.stringify({
            id: `dpl_local_${name}`,
            url: 'local-audit.invalid',
            readyState: 'READY',
            aliasAssigned: true,
          })
        );
      }
      return;
    }
    if (request.method === 'POST' && request.url?.startsWith('/v2/files')) {
      uploads.push({
        digest: request.headers['x-now-digest'],
        authorization: request.headers.authorization,
        body,
      });
      response.writeHead(200, { 'content-type': 'application/json' });
      response.end('{}');
      return;
    }
    response.writeHead(404, { 'content-type': 'application/json' });
    response.end(JSON.stringify({ error: { code: 'not_found' } }));
  });
  await new Promise((resolveListen) => server.listen(0, '127.0.0.1', resolveListen));
  const address = server.address();
  if (!address || typeof address === 'string') throw new Error('no localhost port');
  const events = [];
  try {
    for await (const event of createDeployment(
      {
        token: 'local-fixture-token',
        apiUrl: `http://127.0.0.1:${address.port}`,
        path: fixture.project,
        ...fixture.options,
      },
      { name: `local-${name}` }
    )) {
      events.push(event.type);
    }
  } finally {
    await new Promise((resolveClose, rejectClose) =>
      server.close((error) => (error ? rejectClose(error) : resolveClose()))
    );
  }
  const uploaded = uploads.find((row) => row.digest === digest);
  const advertisedPath = deployments[0]?.files?.find((file) => file.sha === digest)?.file;
  return {
    advertisedPath,
    advertisedAsExpectedInRootPath: advertisedPath === fixture.expectedPath,
    uploadedDigestMatchedOutsideCanary: uploaded?.digest === digest,
    uploadedBytesEqualOutsideCanary: uploaded?.body.equals(fixture.canary) ?? false,
    authorizationStayedOnLocalFixture:
      uploaded?.authorization === 'Bearer local-fixture-token',
    fileUploadedEventObserved: events.includes('file-uploaded'),
    deploymentCompleted: events.includes('alias-assigned'),
  };
}

let exitCode = 1;
try {
  const bulk = await makeBulkRedirectFixture();
  const filePathMap = await makeFilePathMapFixture();
  const bulkInspection = await inspectDeploymentFiles({
    path: bulk.project,
    ...bulk.options,
  });
  const bulkDigest = sha1(bulk.canary);
  const normalInspection = await inspectDeploymentFiles({
    path: bulk.project,
    prebuilt: false,
  });
  const directTraversalInspection = await inspectDeploymentFiles({
    path: bulk.project,
    prebuilt: true,
    vercelOutputDir: join(bulk.project, '.vercel', 'output'),
    bulkRedirectsPath: '../outside',
  });
  const result = {
    package: '@vercel/client@18.2.3',
    bulkRedirect: {
      outsideCanarySelected: bulkInspection.files.some((file) => file.sha === bulkDigest),
      normalDeploymentExcludedOutsideCanary: !normalInspection.files.some(
        (file) => file.sha === bulkDigest
      ),
      directTraversalExcludedOutsideCanary: !directTraversalInspection.files.some(
        (file) => file.sha === bulkDigest
      ),
      ...(await runUpload('bulk', bulk)),
    },
    filePathMap: await runUpload('filepathmap', filePathMap),
    fixture: process.env.KEEP_FIXTURE === '1' ? root : '(removed)',
  };
  console.log(JSON.stringify(result, null, 2));
  const booleans = [result.bulkRedirect, result.filePathMap]
    .flatMap((section) => Object.values(section))
    .filter((value) => typeof value === 'boolean');
  exitCode = booleans.every(Boolean) ? 0 : 1;
} finally {
  if (process.env.KEEP_FIXTURE !== '1') await rm(root, { recursive: true, force: true });
}

process.exitCode = exitCode;
