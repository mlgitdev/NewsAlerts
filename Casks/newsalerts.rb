# Same-repo Homebrew Cask (macOS Apple Silicon).
# Upstream Homebrew/homebrew-cask (formulae.brew.sh) submission is parked until
# self-submission notability is met (>=225 stars, >=90 forks, or >=90 watchers) + notarization.
# Once unparked, always follow: https://github.com/Homebrew/homebrew-cask/blob/HEAD/CONTRIBUTING.md#adding-a-cask
cask "newsalerts" do
  version "3.10.0"
  sha256 "dac6b8ee23c4e9e2aaaad6c23f09dca1999918fbcd56994369ef2f283c1201b1"

  url "https://github.com/mlgitdev/NewsAlerts/releases/download/v#{version}/NewsAlerts-macOS-arm64.dmg",
      verified: "github.com/mlgitdev/NewsAlerts/"
  name "NewsAlerts"
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: ">= :monterey"
  depends_on arch: :arm64

  app "NewsAlerts.app"

  zap trash: [
    "~/Library/Application Support/NewsAlerts",
    "~/Library/Caches/com.mlgitdev.newsalerts",
    "~/Library/Preferences/com.mlgitdev.newsalerts.plist",
  ]

  caveats <<~EOS
    NewsAlerts is currently distributed as an unsigned macOS app bundle.
    If macOS Gatekeeper blocks first launch, clear the quarantine attribute:
      xattr -dr com.apple.quarantine "#{appdir}/NewsAlerts.app"
    or open System Settings -> Privacy & Security -> Open Anyway.

    On corporate/MDM-managed Macs that block unsigned .app bundles, install
    the CLI Formula instead (runs under Homebrew's signed Python 3.11):
      brew install --formula mlgitdev/newsalerts/newsalerts
  EOS
end
