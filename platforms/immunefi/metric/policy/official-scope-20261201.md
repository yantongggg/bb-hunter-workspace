# Metric ongoing Immunefi bug bounty — scope snapshot 2026-12-01

Official program: https://immunefi.com/bug-bounty/metric/information/
Official scope: https://immunefi.com/bug-bounty/metric/scope/
Official resources: https://immunefi.com/bug-bounty/metric/resources/

The program is an ongoing bug bounty, live since 2026-11-10, with a maximum listed bounty of $500,000 and runnable PoC requirement. Assets include Metric's pool contracts, periphery contracts, and oracle / price-provider contracts. The candidate lane here is the public `Metricxyz/oracle-contracts` repository, with any claimed issue ultimately tied to the currently deployed, listed implementation.

Accepted impact examples include an oracle accepting an update without valid Pyth or Chainlink signature or an unauthorized compressed-feed push; direct theft, permanent freezing, insolvency, bypassing admin fee caps or price-provider timelock, and an anchored-pool swap outside its configured band or staleness limit.

Rules relevant to this run: report only an impact that is actually executable in the deployed version; a local-fork runnable PoC is required. Do not test mainnet or testnet deployments. Trusted-role misconduct, malicious pool configuration, incorrect third-party oracle data, off-chain services, and known audit issues are excluded. Known-issue register: https://github.com/Metricxyz/Known_issues.

This snapshot permits source review and local fixture work only. The official page controls if it changes.
