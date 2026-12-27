"""Compile and exercise the SDK keepalive validation and retry expressions on a host."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

src = Path(__file__).resolve().parents[1] / 'src'
core=(src/'airngin.c').read_text()
mqtt=(src/'airngin_mqtt.c').read_text()
validation=core[core.index('    if (full.api_version < 4U)'):core.index('    config = &full;')]
retry=next(l for l in mqtt.splitlines() if 'mt_retry_us = keepalive' in l)
assert mqtt.count('mt_next = now + mt_retry_us;')==3
assert '.session.keepalive = (int)keepalive' in mqtt
assert 'if (api_version == 3U) return offsetof(airngin_config_t, mqtt_keepalive_seconds)' in core
assert (src/'AirNginESP32.cpp').read_text().count('cfg.mqtt_keepalive_seconds = mqttKeepAliveSeconds;')==2
s='''#include <assert.h>
#include <stdint.h>
#define ESP_ERR_INVALID_ARG -1
static int64_t delay(unsigned v,uint32_t n) {
 struct {unsigned api_version;uint32_t mqtt_keepalive_seconds;} full={v,n};
'''+validation+'''
 uint32_t keepalive=full.mqtt_keepalive_seconds;
 int64_t mt_retry_us;
'''+retry+'''
 return mt_retry_us;
}
int main(void){
 assert(delay(3,30)==60000000);
 assert(delay(4,0)==60000000);
 assert(delay(4,1)==-1);
 assert(delay(4,29)==-1);
 assert(delay(4,30)==34500000);
 assert(delay(4,60)==69000000);
 assert(delay(4,65535)==75365250000LL);
 assert(delay(4,65536)==-1);
}
'''
with TemporaryDirectory() as work:
    Path(work, 'bounds.c').write_text(s)
    subprocess.run(['cc', '-Wall', '-Werror', 'bounds.c', '-o', 'bounds'], cwd=work, check=True)
    subprocess.run(['./bounds'], cwd=work, check=True)
print('8 boundary checks passed')
