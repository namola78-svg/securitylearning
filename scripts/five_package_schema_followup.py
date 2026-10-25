"""Additive real-schema and human-review follow-up of the fixed PR118 tree.

No teaching code, network schema retrieval, learner evidence or approvals.
Original PR118 inputs and the PR116 renderer/schema profile remain unchanged.
"""
from __future__ import annotations
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path

from four_package_schema_review import validate as four_schema,local_references_only
from four_package_handoff_render import render_handoff
from five_package_extension import read,local,require,blob,run as five_review,NEW,DIRECTORY

FOLLOWUP=DIRECTORY/'followup-schema'
HANDOFF=DIRECTORY/'HANDOFF_V5.ko.md'
FOUR_HANDOFF=Path('content/reviews/four-package-ontology-20261025/handoff.ko.md')
UPSTREAM='6b812ebdbf06aae3fc9e3fce83417ef30d0893af'


def render_new_handoff(root):
    audit=read(root,DIRECTORY/'extension-audit.json')
    old=read(root,'content/reviews/four-package-ontology-20261025/semantic-review.json')
    package=read(root,NEW/'learning-package.json')
    new={c['id']:c for c in package['concepts']}
    pool={c['key']:c for c in old['existingConcepts']}
    source='https://github.com/namola78-svg/securitylearning/blob/0d28a9d4dfdc30f32fccedfe0ef538c962eb6556/'
    lines=['# 다섯 패키지 의미 검토 안내 — 신규 맥락 후보4건','',
      '2026-10-25 Asia/Seoul · 양쪽 정의와 근거를 보존한 편집 검토 자료 · 사람 판정 없음','',
      '기존29건은 [원형 검토표](../four-package-ontology-20261025/handoff.ko.md)에서 읽는다. 아래4건은 #117에서 제안한 맥락 연결이며 다른 유형의 자료다. 33개 승인 관계나 정식 동일성·선수 관계로 합산하지 않는다.','']
    for index,c in enumerate(audit['newContextCandidates'],1):
        edge=c['original'];subject=new[edge['source']];target=pool[c['existingDefinitionKey']];original=target['original']
        lines+=['## 맥락 후보 '+str(index),'',
          '- 분류: `'+edge['candidateKind']+'` · 편집 predicate: `'+edge['predicate']+'`',
          '- 제안 근거·한계: '+edge['rationaleKo'],
          '- 상태: PROPOSED · 검토자 null · 판정 null · semanticEquivalenceApproved=false · 공개 HOLD','',
          '### 주어: '+subject['titleKo'],'',
          '- ID: `'+subject['id']+'`',
          '- 정의: '+subject['definitionKo'],
          '- 정의 판: `'+package['revision']+'` (package revision이며 개별 개념 승인 판이 아님)',
          '- 편집 독자: `'+package['programme']['id']+'` · EDITORIAL_AUDIENCE_ONLY',
          '- 원형: [고정 package]('+source+str(NEW/'learning-package.json')+') · `/concepts/'+str(package['concepts'].index(subject))+'`']
        linked={e['source'] for e in package['relations'] if e['predicate']=='usesConcept' and e['target']==subject['id']}
        lines+=['- 지원 본문·문제·카드·실습: '+', '.join(n['kind']+'/'+n['code'] for n in package['entities'] if n['id'] in linked),
          '- 문맥 기술 참고: '+'; '.join(r['titleKo']+' · '+r['version']+' · '+r['locator'] for r in package['references']),
          '- 위 참고는 개별 정의 전체·공식 출제 연결·권리의 직접 승인 근거가 아니다.','',
          '### 목적어: '+original.get('prefLabel',{}).get('value',original.get('titleKo',edge['target'])),'',
          '- ID: `'+edge['target']+'` · 검토 키: `'+target['key']+'`',
          '- 정의: '+original.get('definition',original.get('definitionKo','')),
          '- 정의 판: 개별 버전 없음 · 교재 version'+str(target['sourceSnapshot']['versionId'])+' · '+target['sourceSnapshot']['contentRevision'],
          '- 편집 과정 배정: '+', '.join('`'+p+'`' for p in target['programmeIds']),
          '- 원형 위치: `'+target['sourcePath']+'` · `'+target['sourcePointer']+'`',
          '- 대상 값 SHA-256: `'+edge['targetValueSha256']+'`']
        if 'scopeNote' in original:lines.append('- 범위 주석: '+original['scopeNote'])
        for field,label in [('includedScope','포함 범위'),('excludedScope','제외 범위')]:
            if field in original:lines.append('- '+label+': '+'; '.join(original[field]))
        lines+=['','### 사람이 확인할 구분','',
          '두 정의의 포함·제외 범위와 지원 본문이 이 맥락 연결을 뒷받침하는지 검토한다. 같은 ID·이름·표 구조가 의미 동일성이나 공식 과정 동등성을 입증하지 않는다. 판정은 기록하지 않았다.','']
    lines+=['## 보존할 경계','']
    for d in audit['preservedDistinctions']:lines.append('- `'+d['targetCode']+'` / `'+d['decision']+'`: '+d['rationaleKo'])
    lines+=['','정보처리산업기사 공식 기준 판·세부 항목은 미확정이다. 정보처리기사 매핑·배점·공식 동등성을 가져오지 않는다. canonicalId/canonicalRelationId=null, officialMappings=[], canonical/학습 evidence 쓰기0, 전문가/권리 확인/공식 매핑/공개 HOLD·rightsStatus=UNKNOWN·publishable=false.','']
    return '\n'.join(lines)


def validate(root):
    root=root.resolve();manifest=read(root,FOLLOWUP/'inputs.json');observed={}
    require(manifest['upstreamPr116Head']==UPSTREAM and manifest['basePr118Head']=='e1a6205a4c2266878d983372c23e21c377aaa095','FOLLOWUP_SOURCE_HEAD')
    for pin in manifest['files']:
        require(pin['path'] not in observed,'DUPLICATE_FOLLOWUP_PIN')
        raw=local(root,pin['path']).read_bytes();h=hashlib.sha256(raw).hexdigest()
        require(blob(raw)==pin['gitBlobSha'] and h==pin['sha256'],'FOLLOWUP_INPUT_CHANGED:'+pin['path']);observed[pin['path']]=h
    expected_imports={'scripts/four_package_schema_review.py','tests/test_four_package_schema_review.py',str(FOUR_HANDOFF)}
    require(len(manifest['verbatimImports'])==3 and set(manifest['verbatimImports'])==expected_imports and expected_imports<=set(observed),'UPSTREAM_IMPORT_COVERAGE')
    renderer=local(root,'scripts/four_package_handoff_render.py').read_text();node=next(n for n in ast.parse(renderer).body if isinstance(n,ast.FunctionDef) and n.name=='render_handoff')
    function='\n'.join(renderer.splitlines()[node.lineno-1:node.end_lineno])+'\n'
    require(hashlib.sha256(function.encode()).hexdigest()==manifest['upstreamRenderer']['functionSha256'],'UPSTREAM_RENDERER_DRIFT')
    four_data=read(root,'content/reviews/four-package-ontology-20261025/semantic-review.json')
    require(local(root,str(FOUR_HANDOFF)).read_text()==render_handoff(four_data),'FOUR_HANDOFF_RENDER_DRIFT')
    require(local(root,str(HANDOFF)).read_text()==render_new_handoff(root),'FIVE_HANDOFF_RENDER_DRIFT')
    structural=five_review(root)
    inherited=four_schema(root)
    from jsonschema import Draft202012Validator
    from referencing import Registry
    def deny(uri):raise ValueError('EXTERNAL_SCHEMA_RETRIEVAL:'+str(uri))
    schema=read(root,NEW/'package.schema.json');local_references_only(schema);Draft202012Validator.check_schema(schema)
    documents=list(inherited['schemaDocuments']);probes=list(inherited['mutationProbes'])
    for path,kind in [(NEW/'learning-package.json','package'),(NEW/'practice.ko.json','practice'),(Path('content/SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V5.json'),'programmeStatus')]:
        data=read(root,path);validator=Draft202012Validator({**schema,'$ref':'#/$defs/'+kind},registry=Registry(retrieve=deny))
        require(not list(validator.iter_errors(data)),'FIFTH_SCHEMA_DOCUMENT_INVALID:'+str(path))
        documents.append({'path':str(path),'schemaPath':str(NEW/'package.schema.json'),'definition':kind,'status':'PASS'})
        mutations=[('missing-rights',lambda d:d.pop('rightsStatus')),('publication-escalation',lambda d:d.update(publishable=True))]
        if kind=='package':mutations+=[('invented-canonical-id',lambda d:d['entities'][0].update(canonicalId='concept:invented')),('copied-official-mapping',lambda d:d.update(officialMappings=[{'copiedFrom':'M11'}]))]
        for label,mutation in mutations:
            changed=copy.deepcopy(data);mutation(changed);errors=list(validator.iter_errors(changed));require(errors,'FIFTH_SCHEMA_MUTATION_ACCEPTED:'+label)
            probes.append({'path':str(path),'mutation':label,'status':'REJECTED_AS_EXPECTED','validators':sorted({e.validator for e in errors})})
    require(len(documents)==11 and len(probes)==32,'FOLLOWUP_SCHEMA_COVERAGE')
    for path,h in observed.items():require(hashlib.sha256(local(root,path).read_bytes()).hexdigest()==h,'FOLLOWUP_INPUT_CHANGED_DURING_RUN')
    return {'status':'PASS','scope':'ADDITIVE_FIVE_PACKAGE_SCHEMA_AND_REVIEW_HANDOFF_NOT_APPROVAL',
      'engine':'Draft202012Validator','dependencies':inherited['dependencies'],'schemaDocumentCount':11,'rejectedMutationCount':32,
      'schemaDocuments':documents,'mutationProbes':probes,'fourCandidateHandoff':29,'newContextHandoff':4,'verbatimUpstreamFiles':3,
      'structuralReview':structural,'inputSha256':observed,'newTeachingExecutions':0,'canonicalWrites':0,'learnerEvidenceWrites':0,
      'expertApproval':'HOLD','officialMappingApproval':'HOLD','rightsStatus':'UNKNOWN','publicationDecision':'HOLD','publishable':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);args=parser.parse_args()
    try:result=validate(args.root);code=0
    except Exception as exc:result={'status':'FAIL','errorType':type(exc).__name__,'error':str(exc),'publishable':False};code=1
    print(json.dumps(result,ensure_ascii=False,indent=2));return code


if __name__=='__main__':raise SystemExit(main())
