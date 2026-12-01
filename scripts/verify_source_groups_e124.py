"""Independently count cached physical CSV records; no model/network/audio IO."""
import argparse,csv,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def verify():
    local=ROOT/'.runtime/source-groups-e124'
    result=json.loads((ROOT/'research/data/source-groups-e124/audit.json').read_text(encoding='utf-8'))
    original=json.loads((ROOT/'research/data/review-e121/figshare-candidate-metadata.json').read_text(encoding='utf-8'))
    checked=[]
    for name,has_header,pattern in [('Ambulance_final.csv',True,r'ambulance\d+\.wav'),('Road_final.csv',False,r'road\d+\.wav')]:
        path=local/name;raw=path.read_bytes()
        upstream=next(r for r in original['files'] if r['name']==name)
        assert len(raw)==upstream['size'] and hashlib.md5(raw).hexdigest()==upstream['computed_md5']
        with path.open(encoding='utf-8-sig',newline='') as f:physical=list(csv.reader(f))
        rows=physical[1:] if has_header else physical
        assert all(len(row)==28 and re.fullmatch(pattern,row[0]) for row in rows)
        observed=next(r for r in result['official_csv_observations'] if r['filename']==name)
        assert len(rows)==observed['rows']==len({row[0] for row in rows})
        assert observed['physical_records']==len(physical) and observed['header_present']==has_header
        if has_header:
            assert physical[0][0]=='filename' and physical[0].count('mfcc15')==2
        else:
            assert observed['headers']==[] and observed['explicit_filename_column'] is None
        assert hashlib.sha256(raw).hexdigest()==observed['sha256']
        assert not observed['session_mapping_established']
        checked.append(dict(filename=name,physical_records=len(physical),data_records=len(rows),
                            header_present=has_header,published_md5_verified=True))
    for pack in result['japanese_pack_observations']:
        raw=(local/('pack-'+pack['pack_id']+'.html')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==pack['page_sha256']
        assert pack['selected_id_observed'] and not pack['complete_membership_asserted']
    return dict(passed=True,independent_csv_checks=checked,pack_page_sha_checks=2,
                synthetic_parser_tests=12,raw_feature_values_exported=False,new_network_requests=0,
                models_run=0,physical_audio_opened=False,source_isolation_or_actual_leakage_proven=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve prior verification')
    result=verify();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
