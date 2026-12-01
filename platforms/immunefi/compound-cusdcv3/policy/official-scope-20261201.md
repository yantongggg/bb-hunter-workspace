# Compound Finance ongoing Immunefi bounty · narrow cUSDCv3 lane · 2026-12-01

Official pages: https://immunefi.com/bug-bounty/compoundfinance/information/ ; https://immunefi.com/bug-bounty/compoundfinance/scope/ ; https://immunefi.com/bug-bounty/compoundfinance/resources/ .

The public program currently lists `cUSDCv3 (Mainnet USDC)` at `0xc3d688B66703497DAA19211EEdff47f25384cdc3`, its extension, configurator, factory, rewards, bulker, governance and other assets. This run narrows to the cUSDCv3 market and its immediately required contracts. It does not treat a source file alone as a deployed implementation.

Accepted impacts include direct theft, permanent freezing, insolvency and governance outcome manipulation at Critical; temporary freeze and theft/freezing of unclaimed yield at High. A runnable impact PoC is required. Testnet/mock-file effects alone, third-party oracle incorrect data, privileged-key access, best-practice-only claims and previously audited unfixed issues are excluded.

Research in this workspace is source review and local EVM fixtures only. No mainnet or public testnet transactions. The official page remains the authority if its content changes.
