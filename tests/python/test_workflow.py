import shutil,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
WORKFLOW=ROOT/'.github'/'workflows'/'build-deploy.yml'
class WorkflowTests(unittest.TestCase):
    def test_workflow_is_valid_yaml(self):
        if shutil.which('ruby') is None:
            self.skipTest('Ruby is not installed; workflow YAML parsing requires Ruby')
        result=subprocess.run(['ruby','-e','require "yaml"; YAML.load_file(ARGV.fetch(0))',str(WORKFLOW)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_workflow_supports_manual_and_daily_runs(self):
        content=WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('workflow_dispatch:',content);self.assertIn('schedule:',content);self.assertIn("cron: '30 1 * * *'",content)
    def test_workflow_uses_required_secrets_without_printing_them(self):
        content=WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('TMDB_API_KEY: ${{ secrets.TMDB_API_KEY }}',content)
        self.assertIn('LETTERBOXD_RSS_URL: ${{ secrets.LETTERBOXD_RSS_URL }}',content)
        self.assertNotIn('echo $TMDB_API_KEY',content)
    def test_workflow_has_minimum_permissions_and_deploys_site_artifact(self):
        content=WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('contents: write',content);self.assertIn('pages: write',content);self.assertIn('id-token: write',content)
        self.assertIn('path: _site',content);self.assertIn('actions/deploy-pages@v4',content)
    def test_import_cleanup_does_not_claim_to_erase_git_history(self):
        content=WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('git rm -f --ignore-unmatch imports/letterboxd-export.zip',content);self.assertIn('git push',content)
if __name__=='__main__':unittest.main()
