<?php

/*
 * Copyright (C) 2026 EDVNet-UK
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 * 1. Redistributions of source code must retain the above copyright notice,
 *    this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *    notice, this list of conditions and the following disclaimer in the
 *    documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED ``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES,
 * INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 * AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
 * AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY,
 * OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
 * SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
 * INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
 * CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
 * ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 */

namespace OPNsense\CertsMonitoring\Api;

use OPNsense\Base\ApiControllerBase;
use OPNsense\Trust\Ca;
use OPNsense\Trust\Cert;

/**
 * Read-only certificate validity data for monitoring.
 *
 * Only explicitly listed fields may be returned: the trust models also
 * contain private keys.
 *
 * @package OPNsense\CertsMonitoring\Api
 */
class CertificatesController extends ApiControllerBase
{
    private const API_VERSION = 2;

    /**
     * list validity of all certificates and authorities
     * @return array
     */
    public function listAction()
    {
        if (!$this->request->isGet()) {
            $this->response->setStatusCode(405);
            return ['status' => 405, 'message' => 'Method Not Allowed'];
        }

        /* do not lazy load the models, valid_to and in_use would stay empty */
        $items = [];
        foreach ((new Cert())->cert->iterateItems() as $uuid => $node) {
            $is_csr = (string)$node->crt === '' && (string)$node->csr !== '';
            $in_use = (string)$node->in_use === '1';
            $items[] = $this->export('cert', $uuid, $node, $in_use, $is_csr);
        }
        foreach ((new Ca())->ca->iterateItems() as $uuid => $node) {
            $in_use = (int)(string)$node->refcount > 0;
            $items[] = $this->export('ca', $uuid, $node, $in_use, false);
        }

        return ['api_version' => self::API_VERSION, 'items' => $items];
    }

    /**
     * build one result record from an explicit list of fields
     * @return array
     */
    private function export($type, $uuid, $node, $in_use, $is_csr)
    {
        $valid_from = $this->timestamp($node->valid_from);
        $valid_to = $this->timestamp($node->valid_to);

        if ($is_csr) {
            $status = 'csr';
        } else {
            /* readable does not mean valid, expired certificates are included */
            $status = $valid_to === null ? 'invalid' : 'readable';
        }

        return [
            'type' => $type,
            'uuid' => (string)$uuid,
            'descr' => (string)$node->descr,
            'commonname' => (string)$node->commonname,
            'valid_from' => $valid_from,
            'valid_to' => $valid_to,
            'in_use' => $in_use,
            'status' => $status,
        ];
    }

    /**
     * @return int|null unix timestamp, null when the field does not hold one
     */
    private function timestamp($field)
    {
        $value = (string)$field;
        return preg_match('/^-?[0-9]+$/', $value) ? (int)$value : null;
    }
}
