"""
ZDIMP Test Runner
Comprehensive test execution with reporting and coverage analysis
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path
from datetime import datetime
import argparse

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class ZDIMPTestRunner:
    """Advanced test runner for ZDIMP with comprehensive reporting"""
    
    def __init__(self):
        self.project_root = project_root
        self.test_dir = self.project_root / "tests"
        self.reports_dir = self.project_root / "test_reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        # Test categories
        self.test_categories = {
            'unit': [
                'test_ai_orchestrator.py',
                'test_ml_models.py'
            ],
            'integration': [
                'test_integration.py'
            ],
            'performance': [
                'test_performance.py'
            ],
            'security': [
                'test_security.py'
            ],
            'chaos': [
                'test_chaos_engineering.py'
            ]
        }
    
    def run_test_category(self, category: str, verbose: bool = False, coverage: bool = True) -> dict:
        """Run tests for a specific category"""
        print(f"\n🧪 Running {category.upper()} tests...")
        
        if category not in self.test_categories:
            print(f"❌ Unknown test category: {category}")
            return {'success': False, 'error': f'Unknown category: {category}'}
        
        test_files = self.test_categories[category]
        results = {'category': category, 'tests': [], 'summary': {}}
        
        for test_file in test_files:
            test_path = self.test_dir / test_file
            if not test_path.exists():
                print(f"⚠️  Test file not found: {test_file}")
                continue
            
            print(f"  📋 Running {test_file}...")
            result = self._run_pytest(test_path, verbose, coverage)
            results['tests'].append(result)
        
        # Generate summary
        results['summary'] = self._generate_category_summary(results['tests'])
        
        return results
    
    def _run_pytest(self, test_path: Path, verbose: bool = False, coverage: bool = True) -> dict:
        """Run pytest on a specific test file"""
        cmd = ['python', '-m', 'pytest', str(test_path)]
        
        if verbose:
            cmd.append('-v')
        else:
            cmd.append('-q')
        
        if coverage:
            cmd.extend([
                '--cov=core',
                '--cov-report=term-missing',
                '--cov-report=html:test_reports/coverage_html',
                '--cov-report=json:test_reports/coverage.json'
            ])
        
        # Add JSON report
        json_report_path = self.reports_dir / f"pytest_{test_path.stem}.json"
        cmd.extend(['--json-report', f'--json-report-file={json_report_path}'])
        
        # Add performance profiling for performance tests
        if 'performance' in test_path.stem:
            cmd.extend(['--benchmark-json=test_reports/benchmark.json'])
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            return {
                'test_file': test_path.name,
                'success': result.returncode == 0,
                'duration_seconds': duration,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'json_report_path': str(json_report_path) if json_report_path.exists() else None
            }
            
        except subprocess.TimeoutExpired:
            return {
                'test_file': test_path.name,
                'success': False,
                'duration_seconds': 600,
                'error': 'Test execution timed out',
                'return_code': -1
            }
        except Exception as e:
            return {
                'test_file': test_path.name,
                'success': False,
                'duration_seconds': 0,
                'error': str(e),
                'return_code': -1
            }
    
    def _generate_category_summary(self, test_results: list) -> dict:
        """Generate summary for a test category"""
        total_tests = len(test_results)
        successful_tests = sum(1 for t in test_results if t['success'])
        failed_tests = total_tests - successful_tests
        total_duration = sum(t['duration_seconds'] for t in test_results)
        
        return {
            'total_test_files': total_tests,
            'successful_files': successful_tests,
            'failed_files': failed_tests,
            'success_rate': (successful_tests / total_tests * 100) if total_tests > 0 else 0,
            'total_duration_seconds': total_duration,
            'average_duration_per_file': total_duration / total_tests if total_tests > 0 else 0
        }
    
    def run_all_tests(self, verbose: bool = False, coverage: bool = True) -> dict:
        """Run all test categories"""
        print("🚀 Starting ZDIMP Comprehensive Test Suite")
        print("=" * 60)
        
        overall_start = time.time()
        all_results = {
            'timestamp': datetime.utcnow().isoformat(),
            'categories': {},
            'overall_summary': {}
        }
        
        # Run each category
        for category in self.test_categories.keys():
            try:
                category_result = self.run_test_category(category, verbose, coverage)
                all_results['categories'][category] = category_result
                
                # Print category summary
                if 'summary' in category_result:
                    summary = category_result['summary']
                    print(f"\n📊 {category.upper()} Summary:")
                    print(f"  ✅ Success Rate: {summary['success_rate']:.1f}%")
                    print(f"  ⏱️  Duration: {summary['total_duration_seconds']:.1f}s")
                    print(f"  📁 Files: {summary['successful_files']}/{summary['total_test_files']}")
                
            except Exception as e:
                print(f"❌ Error running {category} tests: {e}")
                all_results['categories'][category] = {
                    'success': False,
                    'error': str(e)
                }
        
        overall_end = time.time()
        overall_duration = overall_end - overall_start
        
        # Generate overall summary
        all_results['overall_summary'] = self._generate_overall_summary(
            all_results['categories'], overall_duration
        )
        
        # Save comprehensive report
        self._save_comprehensive_report(all_results)
        
        # Print overall summary
        self._print_overall_summary(all_results['overall_summary'])
        
        return all_results
    
    def _generate_overall_summary(self, category_results: dict, total_duration: float) -> dict:
        """Generate overall test summary"""
        total_categories = len(category_results)
        successful_categories = sum(
            1 for cat_result in category_results.values() 
            if cat_result.get('summary', {}).get('success_rate', 0) == 100
        )
        
        total_test_files = sum(
            cat_result.get('summary', {}).get('total_test_files', 0)
            for cat_result in category_results.values()
        )
        
        successful_test_files = sum(
            cat_result.get('summary', {}).get('successful_files', 0)
            for cat_result in category_results.values()
        )
        
        return {
            'total_categories': total_categories,
            'successful_categories': successful_categories,
            'total_test_files': total_test_files,
            'successful_test_files': successful_test_files,
            'overall_success_rate': (successful_test_files / total_test_files * 100) if total_test_files > 0 else 0,
            'total_duration_seconds': total_duration,
            'categories_summary': {
                cat: result.get('summary', {}).get('success_rate', 0)
                for cat, result in category_results.items()
            }
        }
    
    def _save_comprehensive_report(self, results: dict):
        """Save comprehensive test report"""
        report_path = self.reports_dir / f"comprehensive_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n📄 Comprehensive report saved: {report_path}")
        
        # Also save latest report
        latest_path = self.reports_dir / "latest_report.json"
        with open(latest_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
    
    def _print_overall_summary(self, summary: dict):
        """Print overall test summary"""
        print("\n" + "=" * 60)
        print("🏆 ZDIMP TEST SUITE RESULTS")
        print("=" * 60)
        
        print(f"📊 Overall Success Rate: {summary['overall_success_rate']:.1f}%")
        print(f"⏱️  Total Duration: {summary['total_duration_seconds']:.1f}s")
        print(f"📁 Test Files: {summary['successful_test_files']}/{summary['total_test_files']}")
        print(f"📂 Categories: {summary['successful_categories']}/{summary['total_categories']}")
        
        print("\n📋 Category Breakdown:")
        for category, success_rate in summary['categories_summary'].items():
            status = "✅" if success_rate == 100 else "⚠️" if success_rate >= 80 else "❌"
            print(f"  {status} {category.upper()}: {success_rate:.1f}%")
        
        # Overall assessment
        overall_rate = summary['overall_success_rate']
        if overall_rate == 100:
            print("\n🎉 ALL TESTS PASSED! ZDIMP is ready for production.")
        elif overall_rate >= 90:
            print("\n✅ Excellent! ZDIMP shows high reliability.")
        elif overall_rate >= 80:
            print("\n⚠️  Good, but some issues need attention.")
        elif overall_rate >= 60:
            print("\n🔧 Multiple issues detected. Review and fix before deployment.")
        else:
            print("\n❌ Critical issues detected. Extensive fixes required.")
    
    def run_smoke_tests(self) -> bool:
        """Run quick smoke tests for basic functionality"""
        print("💨 Running ZDIMP Smoke Tests...")
        
        smoke_tests = [
            'test_ai_orchestrator.py::TestAIOrchestrator::test_collect_database_metrics_success',
            'test_ml_models.py::TestMLModelManager::test_manager_initialization',
            'test_integration.py::TestEndToEndMigration::test_complete_migration_workflow_success'
        ]
        
        for test in smoke_tests:
            cmd = ['python', '-m', 'pytest', '-v', test]
            result = subprocess.run(cmd, cwd=self.project_root, capture_output=True)
            
            if result.returncode != 0:
                print(f"❌ Smoke test failed: {test}")
                return False
            else:
                print(f"✅ Smoke test passed: {test}")
        
        print("💨 All smoke tests passed!")
        return True
    
    def generate_coverage_report(self):
        """Generate detailed coverage report"""
        print("📊 Generating coverage report...")
        
        cmd = [
            'python', '-m', 'pytest',
            '--cov=core',
            '--cov-report=html:test_reports/coverage_html',
            '--cov-report=term',
            '--cov-report=json:test_reports/coverage.json',
            'tests/'
        ]
        
        result = subprocess.run(cmd, cwd=self.project_root)
        
        if result.returncode == 0:
            print("✅ Coverage report generated successfully!")
            print(f"📄 HTML report: {self.reports_dir}/coverage_html/index.html")
            print(f"📄 JSON report: {self.reports_dir}/coverage.json")
        else:
            print("❌ Failed to generate coverage report")
    
    def run_performance_benchmarks(self):
        """Run performance benchmarks"""
        print("⚡ Running performance benchmarks...")
        
        cmd = [
            'python', '-m', 'pytest',
            'tests/test_performance.py',
            '--benchmark-json=test_reports/benchmark.json',
            '-v'
        ]
        
        result = subprocess.run(cmd, cwd=self.project_root)
        
        if result.returncode == 0:
            print("✅ Performance benchmarks completed!")
            print(f"📄 Benchmark report: {self.reports_dir}/benchmark.json")
        else:
            print("❌ Performance benchmarks failed")

def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(description="ZDIMP Comprehensive Test Suite")
    parser.add_argument(
        '--category',
        choices=['unit', 'integration', 'performance', 'security', 'chaos', 'all'],
        default='all',
        help='Test category to run'
    )
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--no-coverage', action='store_true', help='Skip coverage analysis')
    parser.add_argument('--smoke', action='store_true', help='Run smoke tests only')
    parser.add_argument('--coverage-only', action='store_true', help='Generate coverage report only')
    parser.add_argument('--benchmark', action='store_true', help='Run performance benchmarks only')
    
    args = parser.parse_args()
    
    runner = ZDIMPTestRunner()
    
    if args.smoke:
        success = runner.run_smoke_tests()
        sys.exit(0 if success else 1)
    
    if args.coverage_only:
        runner.generate_coverage_report()
        sys.exit(0)
    
    if args.benchmark:
        runner.run_performance_benchmarks()
        sys.exit(0)
    
    # Main test execution
    coverage = not args.no_coverage
    
    if args.category == 'all':
        results = runner.run_all_tests(verbose=args.verbose, coverage=coverage)
        overall_success = results['overall_summary']['overall_success_rate'] >= 80
    else:
        category_result = runner.run_test_category(args.category, args.verbose, coverage)
        overall_success = category_result.get('summary', {}).get('success_rate', 0) >= 80
    
    # Exit with appropriate code
    sys.exit(0 if overall_success else 1)

if __name__ == "__main__":
    main()
