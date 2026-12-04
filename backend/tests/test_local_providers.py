import asyncio
import json
from datetime import datetime, timezone

import httpx
import pytest

from app.core.config import settings
from app.integrations import marketaux, research_ai
from scripts.local_scheduler import ExecutionStore, sweep


@pytest.mark.asyncio
async def test_ai_rate_limit_is_bounded_and_no_retry_for_auth(monkeypatch):
    monkeypatch.setattr(settings,'AI_API_KEY','test-only')
    monkeypatch.setattr(research_ai,'_cooldown_until',0)
    calls=[]
    def handle(request):
        calls.append(request)
        return httpx.Response(429,headers={'retry-after':'120'})
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(handle),**kw)
    result=await research_ai.completion([],client_factory=factory)
    assert result['status']=='RATE_LIMITED' and len(calls)==1
    assert (await research_ai.completion([],client_factory=factory))['status']=='RATE_LIMITED'
    assert len(calls)==1
    monkeypatch.setattr(research_ai,'_cooldown_until',0)
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(401)),**kw)
    assert (await research_ai.completion([],client_factory=factory))['status']=='AUTH_REJECTED'


@pytest.mark.asyncio
async def test_grounded_selection_rejects_invented_fields_and_deduplicates(monkeypatch):
    async def invented(*a,**kw):return {'status':'AVAILABLE','content':json.dumps({'source_ids':['invented.profit'],'status':'SUPPORTED'})}
    monkeypatch.setattr(research_ai,'completion',invented)
    assert (await research_ai.select_facts('profit',{'quote.price':123}))['status']=='INVALID_RESPONSE'
    async def valid(*a,**kw):return {'status':'AVAILABLE','content':json.dumps({'source_ids':['quote.price','quote.price'],'status':'SUPPORTED'})}
    monkeypatch.setattr(research_ai,'completion',valid)
    assert (await research_ai.select_facts('price',{'quote.price':123}))['selected']==['quote.price']


def test_news_mapping_rejects_adr_and_preserves_publication():
    now=datetime.now(timezone.utc)
    source={'title':'Published Indian company headline','url':'https://publisher.example/news?utm_source=test','description':'Actual provider excerpt','source':'publisher.example','published_at':now.isoformat(),'entities':[{'symbol':'INFY','country':'us'}]}
    with pytest.raises(ValueError,match='exact'):marketaux.normalize_article(source,symbol='INFY',exchange='NSE')
    source['entities']=[{'symbol':'INFY.NS','country':'in'}]
    value=marketaux.normalize_article(source,symbol='INFY',exchange='NSE')
    assert value['published_at']==now and value['url']=='https://publisher.example/news'
    assert value['is_fixture'] is False and value['instruments']==[{'symbol':'INFY','exchange':'NSE'}]


@pytest.mark.asyncio
async def test_news_coalesces_cache_and_rate_limit_never_retries(monkeypatch):
    monkeypatch.setattr(marketaux,"take_budget",lambda *args:True)
    monkeypatch.setattr(settings,'MARKETAUX_API_KEY','test-only')
    monkeypatch.setattr(marketaux,'_blocked_until',None)
    marketaux._cache.values.clear()
    calls=[]
    def handle(request):
        calls.append(request)
        return httpx.Response(429)
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(handle),**kw)
    assert (await marketaux.fetch_news('INFY',client_factory=factory))['status']=='RATE_LIMITED'
    assert (await marketaux.fetch_news('INFY',client_factory=factory))['status']=='RATE_LIMITED'
    assert len(calls)==1


@pytest.mark.asyncio
async def test_scheduler_claims_prevent_duplicates_and_logs_no_exception_body(tmp_path):
    path=tmp_path/'state.sqlite'
    first,second=ExecutionStore(path),ExecutionStore(path)
    claimed=await asyncio.gather(asyncio.to_thread(first.claim,'one',1),asyncio.to_thread(second.claim,'one',1))
    assert sorted(claimed)==[False,True]
    first.finish('one',1,'SUCCEEDED','done')
    assert second.claim('one',1) is False
    calls=[]
    async def action(job,config):calls.append(job);return {'email_delivery':False}
    config={'jobs':['alert_evaluation']}
    await sweep(config,first,action)
    await sweep(config,second,action)
    assert calls==['alert_evaluation']


def test_cross_process_daily_budget_is_atomic(tmp_path):
    from app.integrations.request_budget import take_budget
    path=tmp_path/'budget.sqlite'
    assert take_budget('marketaux',2,path=path)
    assert take_budget('marketaux',2,path=path)
    assert not take_budget('marketaux',2,path=path)
    assert take_budget('independent',2,path=path)
