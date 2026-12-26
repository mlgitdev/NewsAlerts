# Same-repo Homebrew Cask (macOS Apple Silicon).
# Upstream Homebrew/homebrew-cask (formulae.brew.sh) submission is parked until
# self-submission notability is met (>=225 stars, >=90 forks, or >=90 watchers) + notarization.
# Once unparked, always follow: https://github.com/Homebrew/homebrew-cask/blob/HEAD/CONTRIBUTING.md#adding-a-cask
cask "newsalerts" do
  version "3.11.0"
  sha256 "221293f4e3ca74fe1479ed67624055d2fa4402e366f5a9f8f26cf9e93f0d2bd9"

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
