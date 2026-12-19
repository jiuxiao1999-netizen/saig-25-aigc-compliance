import sys,io,c2pa,json

def read(fmt,b):
    context=c2pa.Context.from_dict({'verify':{'remote_manifest_fetch':False,'ocsp_fetch':False,'verify_trust':False,'verify_after_reading':True}})
    with c2pa.Reader(fmt,io.BytesIO(b),context=context) as reader:
        obj=json.loads(reader.json())
        m=obj['manifests'][obj['active_manifest']]
        sig=m.get('signature_info') or {}
        acts=[x for x in m.get('assertions',[]) if x['label'].startswith('c2pa.actions')]
        state=reader.get_validation_state()
        results=(obj.get('validation_results') or {}).get('activeManifest',{})
        codes=[a['code'] for a in results.get('success',[])]
        passed=state in ('Valid','Trusted') and 'claimSignature.validated' in codes and not results.get('failure')
        return dict(issuer=sig.get('issuer'),subject=sig.get('common_name'),claim_generator=m.get('claim_generator') or m.get('claim_generator_info'),
                    actions=acts,trainedAlgorithmicMedia='trainedAlgorithmicMedia' in json.dumps(acts),
                    validation_status=obj.get('validation_status',[]),state=state,verified=passed)

if __name__=='__main__':
    print(json.dumps(read(sys.argv[1],sys.stdin.buffer.read()),ensure_ascii=False))
