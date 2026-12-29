"""Check the published lab parameters locally, without AWS credentials."""
import ipaddress
import json
from pathlib import Path
import unittest

TEMPLATE = json.loads((Path(__file__).parent / 'infra' / 'ohio.json').read_text(encoding='utf-8'))
RESOURCES = TEMPLATE['Resources']


def props(key):
    return RESOURCES[key]['Properties']


class OhioTemplateTests(unittest.TestCase):
    def test_local_references(self):
        def check(value):
            if isinstance(value, dict):
                if 'Ref' in value:
                    self.assertIn(value['Ref'], RESOURCES.keys() | TEMPLATE['Parameters'].keys())
                if 'Fn::GetAtt' in value:
                    self.assertIn(value['Fn::GetAtt'][0], RESOURCES)
                if 'DependsOn' in value:
                    deps = value['DependsOn']
                    for name in deps if isinstance(deps, list) else [deps]:
                        self.assertIn(name, RESOURCES)
                for item in value.values():
                    check(item)
            elif isinstance(value, list):
                for item in value:
                    check(item)
        check(TEMPLATE)

    def test_subnets_and_fleet(self):
        network = ipaddress.ip_network(props('Network')['CidrBlock'])
        subnets = [v['Properties'] for v in RESOURCES.values() if v['Type'] == 'AWS::EC2::Subnet']
        self.assertEqual(4, len(subnets))
        cidrs = [ipaddress.ip_network(s['CidrBlock']) for s in subnets]
        for i, block in enumerate(cidrs):
            self.assertTrue(block.subnet_of(network))
            self.assertFalse(any(block.overlaps(other) for other in cidrs[:i]))
        fleet = props('Fleet')
        self.assertEqual([int(fleet[k]) for k in ('MinSize','DesiredCapacity','MaxSize')], [2,2,4])
        private = [s['Ref'] for s in fleet['VPCZoneIdentifier']]
        self.assertEqual(set(private), {'Privatea','Privateb'})
        self.assertEqual(2, len({props(s)['AvailabilityZone'] for s in private}))
        self.assertTrue(all(not props(s)['MapPublicIpOnLaunch'] for s in private))

    def test_application_and_health_checks(self):
        group = props('Targets')
        self.assertEqual((group['Port'], group['HealthCheckPath']), (8080, '/health'))
        self.assertEqual((group['UnhealthyThresholdCount'], group['HealthyThresholdCount']), (2, 2))
        self.assertEqual(props('Fleet')['HealthCheckType'], 'ELB')
        self.assertEqual(props('Fleet')['TargetGroupARNs'], [{'Ref':'Targets'}])
        rule, = props('WebNodes')['SecurityGroupIngress']
        self.assertEqual(rule['SourceSecurityGroupId'], {'Ref':'WebEntry'})
        self.assertEqual((rule['FromPort'],rule['ToPort']), (8080,8080))
        launch = props('Template')['LaunchTemplateData']
        self.assertEqual(launch['ImageId'], {'Ref':'AmazonLinuxImage'})
        self.assertIn('http.server 8080', launch['UserData']['Fn::Base64'])

    def test_monitoring(self):
        self.assertEqual(60, props('Scaling')['TargetTrackingConfiguration']['TargetValue'])
        alarm = props('Alarm')
        self.assertEqual((alarm['MetricName'], alarm['Threshold']), ('HealthyHostCount', 2))
        self.assertEqual(alarm['AlarmActions'], [{'Ref':'Notifications'}])
