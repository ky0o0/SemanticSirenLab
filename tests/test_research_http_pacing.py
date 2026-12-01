import sys,unittest
from pathlib import Path
from email.message import Message
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from research_http_pacing import next_allowed,rate_deadline


class Pacing(unittest.TestCase):
    def test_no_history_immediate(self):self.assertEqual(next_allowed({},100),(100,[]))
    def test_minimum_request_gap(self):self.assertEqual(next_allowed({'request_epochs':[99]},100)[0],103)
    def test_rolling_hour_cap(self):
        history=list(range(500,540));until,kept=next_allowed({'request_epochs':history},1000)
        self.assertEqual(until,4100);self.assertEqual(len(kept),40)
    def test_expired_requests_do_not_count(self):
        until,kept=next_allowed({'request_epochs':[1]*40},3601)
        self.assertEqual((until,kept),(3601,[]))
    def test_server_wait_not_shortened(self):
        self.assertEqual(next_allowed({'request_epochs':[],'server_not_before_epoch':9999},100)[0],9999)
    def test_no_unknown_header_retry_for_one_hour(self):self.assertEqual(rate_deadline({},100),3700)
    def test_long_retry_after_honored(self):self.assertEqual(rate_deadline({'Retry-After':'7200'},100),7300)
    def test_long_ratelimit_t_honored(self):self.assertEqual(rate_deadline({'RateLimit':'"api";r=0;t=8000'},100),8100)
    def test_invalid_and_negative_header_keep_conservative_wait(self):
        for value in ('-1','NaN','Infinity','garbage'):
            self.assertEqual(rate_deadline({'Retry-After':value},100),3700)
    def test_http_date_honored(self):
        self.assertEqual(rate_deadline({'Retry-After':'Thu, 01 Jan 1970 03:00:00 GMT'},100),10800)
    def test_case_insensitive_real_http_headers(self):
        headers=Message();headers['retry-after']='9000'
        self.assertEqual(rate_deadline(headers,100),9100)


if __name__=='__main__':unittest.main()
